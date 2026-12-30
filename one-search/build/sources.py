"""Readers for the Dead Sea Scrolls and the Cairo Geniza, and the counts of later works.

Each source is built into its own folder with its own licence line, so any one can be taken away by deleting its
folder and its row in sources.json. Token rule for these texts (TOKENS): split at spaces; brackets, stars and other
editors' marks are dropped; a word with an unreadable letter, or a stretch of lost text, keeps its place but matches
nothing, so a phrase is never found across a hole; "/12" marks the start of line 12 and takes no place.
"""
import collections,glob,json,os,re,unicodedata
from xml.etree import ElementTree
HERE=os.path.dirname(os.path.abspath(__file__));DATA=os.path.join(HERE,'..','..','data')
load=lambda p:json.load(open(os.path.join(DATA,p),encoding='utf8'))
HEB=re.compile('[א-ת]');NOT=re.compile('[^א-ת]')
MIDRASH='Transcriptions.txt'

LETTER="A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u1e00-\u1eff\u0370-\u03ff\u1f00-\u1fff"
LATIN=re.compile(f"[{LETTER}][{LETTER}\u0300-\u036f]*(?:['’][{LETTER}\u0300-\u036f]+)*")
def plain(w):
    """an English, Latin or Greek word as it is looked up: small letters, no accents, no 's"""
    w=re.sub('[\u0300-\u036f]','',unicodedata.normalize('NFD',w)).lower().replace('’',"'").replace('ς','σ').replace('ϲ','σ')
    return re.sub("'","",re.sub("'s$","",w))

def tokens(t,every=False):
    """-> words ('' for a hole), and 1 for each word filled in entirely by editors"""
    W=[];L=[];inside=False
    for x in t.split():
        full=True;any_=False
        for c in x:
            if c=='[':inside=True
            elif c==']':inside=False
            elif 'א'<=c<='ת' or every and c.isalpha():any_=True;full=full and inside
        if x[0]=='/':continue
        if '…' in x or '◦' in x:
            # letters joined to a hole are part of a broken word
            W.append('');L.append(0)
        elif any_:W.append(NOT.sub('',x) or plain(''.join(c for c in x if c.isalpha() or '\u0300'<=c<='\u036f')));L.append(int(full))
    return W,L

# ---- the Bible's verses, numbered through Tanakh ----
def verses():
    R=[]
    for b in load('bible-words/meta.json')['b']:
        for c,k in enumerate(b[5],1):R+=[f'{b[0]} {c}:{v}' for v in range(1,k+1)]
    return R
def scroll_books():
    M=load('scrolls/meta.json');S=M['s'];out=[]
    for i,(label,name,bible,first,place) in enumerate(S):
        out.append(dict(s='Q',t=label,e=name,k='Bible copies' if bible else 'Other scrolls',y=-100,p=place,lines=(first,S[i+1][3] if i+1<len(S) else M['lines']),bible=bible))
    return out
_rows=None
def rows():
    global _rows
    if _rows is None:
        _rows=[r for i in range(len(glob.glob(DATA+'/scrolls/t/*.json'))) for r in load(f'scrolls/t/{i}.json')]
    return _rows
_at=None
def verse_starts():
    """v.txt -> {line: [(token, verse number or -1)...]} where the verse changes"""
    global _at
    if _at is None:
        _at={};i=0;p=-1
        for e in open(DATA+'/scrolls/v.txt',encoding='utf8').read().strip().split(','):
            a=e.split('.');i+=int(a[0],36);k=int(a[1],36);d=a[2] if len(a)>2 else None
            v=p+1 if d is None else -1 if d=='-' else p-int(d[1:],36) if d[0]=='~' else p+int(d,36)
            if v>=0:p=v
            _at.setdefault(i,[]).append((k,v))
    return _at
def read_scroll(b):
    """a Bible copy is cut at each verse, any other scroll at each column or fragment -> (place, text, reference)"""
    R=rows();A=verse_starts();V=verses() if b['bible'] else [];out=[];cur=[];key=None;now=-1
    def end():
        nonlocal cur
        t=' '.join(cur)
        if HEB.search(re.sub(r'/\S+','',t)):out.append((key[0],t,V[key[1]] if key[1]>=0 else ''))
        cur=[]
    for i in range(*b['lines']):
        f,l,_,t=R[i];sw=dict(A.get(i,[])) if b['bible'] else {};T=t.split(' ')
        if i==b['lines'][0]:now=-1
        fresh=True;inside=False
        for k,x in enumerate(T):
            if k in sw:now=sw[k]
            # a verse that runs into the next column stays whole
            if key is None or now!=key[1] or now<0 and f!=key[0]:
                # a cut in the middle of filled-in words closes the bracket here and opens it again there
                if inside and cur:cur[-1]+=']'
                if cur:end()
                key=(f,now);fresh=True
                if inside:x='['+x
            if fresh:cur.append('/'+(f'{f}:{l}' if f!=key[0] else l).replace(' ','_'));fresh=False
            cur.append(x)
            for c in x:inside=True if c=='[' else False if c==']' else inside
    if cur:end()
    return out

# ---- Princeton Geniza Project ----
def geniza_books():
    return [dict(s='P',t='Princeton Geniza Project',k='Cairo Geniza',file=os.path.basename(f)) for f in sorted(glob.glob(DATA+'/geniza/p/d/*.json'),key=lambda f:int(os.path.basename(f)[:-5]))]
def hand(t):
    """typed transcriptions: lost text written as [...], . . . or a bracket on its own becomes …"""
    t=re.sub('[\u0591-\u05bd\u05bf-\u05c5\u05c7\u0300-\u036f\u200b-\u200f\u2060\ufeff]','',t.replace('\u05be',' '))
    t=re.sub(r'\[[\s.…\-–?]*\]|\.(?:\s?\.)+|…',' … ',t)
    t=re.sub(r'(?<=[א-ת\]])/(?=[א-ת\[])','',t)   # letters written above the line
    t=re.sub(r'(?<=[א-ת])([,;:.!|]+)(?=[א-ת])',r'\1 ',t)
    t=re.sub(r'(?<!\S)[\[\]]+(?!\S)',' … ',t)
    t=re.sub(r'(?<!\S)/+',' ',t)
    return re.sub(r'(?:… )+…','…',' '.join(t.split()))
def year(d):
    m=re.match(r'~?(\d{3,4})',d or '');return int(m[1]) if m else 0
def typed(r):
    return len(HEB.findall(r[5] or ''))>=8
def geniza_ids():
    """each passage's place in data/geniza/p, the site's own list of these documents"""
    per=load('geniza/p/meta.json')['per'];return [int(b['file'][:-5])*per+i for b in geniza_books() for i,r in enumerate(load('geniza/p/d/'+b['file'])) if typed(r)]
def read_geniza(b):
    out=[]
    for r in load('geniza/p/d/'+b['file']):
        if typed(r):
            out.append((r[2],hand(r[5]),'',year(r[3]),[r[0],r[1],r[3],(r[4] or '')[:240]]))
    return out

# ---- MiDRASH: every photographed page, read by computer ----
def midrash_books(src,step=8_000_000):
    f=os.path.join(src,MIDRASH);n=os.path.getsize(f);out=[]
    with open(f,'rb') as h:
        cut=[0]
        for a in range(step,n,step):
            h.seek(a);h.readline()
            while True:
                p=h.tell();l=h.readline()
                if not l or l.startswith(b'==>'):break
            if p>cut[-1] and p<n:cut.append(p)
    for a,b in zip(cut,cut[1:]+[n]):out.append(dict(s='M',t='MiDRASH',k='Cairo Geniza, read by computer',span=(a,b),src=f))
    return out
def pages(b):
    with open(b['src'],'rb') as h:h.seek(b['span'][0]);t=h.read(b['span'][1]-b['span'][0]).decode('utf8','replace')
    for p in t.split('==> ')[1:]:
        head,_,body=p.partition('\n');yield head.split(' <==')[0].strip(),body
def read_midrash(b):
    out=[]
    for name,t in pages(b):
        t=re.sub('[\u0591-\u05bd\u05bf-\u05c7\u200b-\u200f\u2060\ufeff]','',t.replace('\u05be',' '))
        # a line marker needs no number: the page is shown beside its photograph
        t=re.sub(r'(?<=[א-ת])([,;:.!|/]+)(?=[א-ת])',r'\1 ',re.sub(r'[\[\]]+','…',re.sub(r'[/…◦]','',t)))   # the edge of a tear
        t=' '.join(' / '.join(l for l in (' '.join(l.split()) for l in t.split('\n')) if l).split())
        if len(HEB.findall(t))>=8:out.append((name,t,''))
    return out

# ---- Dicta library: which volumes are used ----
# printed in 1930 or earlier (the year of this copy). Left out: volumes with no single print year, and authors known to have died after 1955
DICTA_YEAR=1930
DICTA_LATE={'Rabbi Yaakov Yitzchok Ruderman','Rabbi Yitzchak Isaac Krasilshchikov','Rabbi Pinchas Epstein','Moshe Rosen','Rabbi Tzadka Hutzin'}
def dicta(D):return [i for i,x in enumerate(D) if isinstance(x['printYear'],int) and x['printYear']<=DICTA_YEAR and x['authorEnglish'] not in DICTA_LATE]

# ---- Inscriptions of Israel/Palestine (Brown University), SOURCES/iip/*.xml ----
TEI='{http://www.tei-c.org/ns/1.0}'
def inscription(d):
    """one reading of the stone: editors' letters in [ ], holes as …, "/3" at the start of line 3"""
    out=[];line=1
    def go(e):
        nonlocal line
        t=e.tag.replace(TEI,'') if isinstance(e.tag,str) else '';kids=list(e)
        if t in('am','figDesc','figure','note','head','') :pass
        elif t=='lb':
            line+=1;out.append('' if (e.get('break') or '')[:1]=='n' else f' /{line} ')
        elif t in('gap','space'):out.append(' … ' if e.get('reason')=='lost' or t=='space' else '…')
        elif t=='choice':
            k=[x for x in kids if x.tag in(TEI+'corr',TEI+'reg')] or kids[:1]
            for x in k[:1]:go(x)
        elif t=='g' and not (e.text or '').strip().isalpha():pass
        else:
            q=t=='supplied'
            if q:out.append('[')
            out.append(e.text or '')
            for x in kids:go(x);out.append(x.tail or '')
            if q:out.append(']')
    go(d);t=''.join(out).replace('\u05be',' ')
    t=re.sub('[\u0591-\u05c7\u200b-\u200f\ufeff]','',t)
    return re.sub(r'(?:… )+…','…',' '.join(t.split()))
def inner(e):return (' ' if e.tag==TEI+'lb' and e.get('break')!='no' else '')+(e.text or '')+''.join(inner(k)+(k.tail or '') for k in e)
_iip=None
def inscriptions(src):
    global _iip
    if _iip is None:
        _iip=[]
        for f in sorted(glob.glob(os.path.join(src,'iip','*.xml'))):
            try:r=ElementTree.parse(f).getroot()
            except ElementTree.ParseError:continue
            one=lambda p:next((' '.join(''.join(x.itertext()).split()) for x in r.iter(TEI+p) if ''.join(x.itertext()).strip()),'')
            d=next(r.iter(TEI+'date'),None);Y=[int(d.get(k)) for k in('notBefore','notAfter') if d is not None and re.fullmatch(r'-?\d+',d.get(k) or '')]
            D=[x for x in r.iter(TEI+'div')]
            text=next((x for x in D if x.get('subtype')=='transcription'),None);en=next((x for x in D if x.get('type')=='translation'),None)
            en=re.sub(r'(?<=\w)-(?=\w)',' - ',' '.join(inner(en).split())) if en is not None else ''
            info=next((x for x in r.iter(TEI+'msItem')),None);info=' '.join(''.join(info.itertext()).split()) if info is not None else ''
            _iip.append(dict(id=os.path.basename(f)[:-4],where=re.sub(r'[\d.,\s]+$','',one('settlement')) or one('region'),y=sum(Y)//len(Y) if Y else 0,info=info,text=(inscription(text) if text is not None else '')+(' /en … '+en if re.search('[A-Za-z]',en) else '')))
    return _iip

# ---- how many later works link to each Sefaria passage (data/links/works.txt) ----
def works():
    C={};pre=''
    for l in open(DATA+'/links/works.txt',encoding='utf8').read().split('\n')[1:]:
        if not l:continue
        h,_,s=l.partition(' ');pre=pre[:int(h[0],36)]+h[1:];n=0
        for d,v in re.findall(r'([0-9a-z]*)(\.|,[0-9a-z]+;)',s):
            n+=int(d,36) if d else 1;C[pre+'%04d'%n]=1 if v=='.' else int(v[1:-1],36)
    return C
