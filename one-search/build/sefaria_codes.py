"""Sefaria's library-order code of a passage, from its table of contents and book outlines (SOURCES/index.json, SOURCES/schemas/)."""
import glob,json,os,re
NUM=re.compile(r'^\d+[ab]?$')
def reader(src):
    C={};N={}
    def walk(n,code):
        for i,x in enumerate(n):
            c=code+format(i,'03') if code else 'A'+format(i,'03')
            if 'contents' in x:walk(x['contents'],c)
            elif 'title' in x:C[x['title']]=c
    walk(json.load(open(os.path.join(src,'index.json'))),'')
    name=lambda n:n.get('enTitle') or n.get('title') or next((t['text'] for t in n.get('titles',[]) if t.get('lang')=='en' and t.get('primary')),None) or n.get('sharedTitle')
    def put(full,code,n):
        o=(n.get('index_offsets_by_depth') or {}).get('2');N[full]=(code,n.get('addressTypes') or [],o if o and not isinstance(o[0],list) else None)
    for f in glob.glob(os.path.join(src,'schemas','*.json')):
        try:j=json.load(open(f))
        except ValueError:continue
        t=j['title'];s=j.get('schema') or {}
        if t not in C:continue
        if not s.get('nodes'):put(t,C[t],s);continue
        k=[0]
        def rec(ns,pre):
            for n in ns:
                k[0]+=1;me=k[0];full=pre if n.get('default') or n.get('key')=='default' else pre+', '+(name(n) or '')
                if n.get('nodes'):rec(n['nodes'],full)
                elif n.get('nodeType')!='DictionaryNode':put(full,C[t]+format(me,'03'),n)
        rec(s['nodes'],t)
    def code(r):
        h,_,a=r.rpartition(' ')
        n=N.get(h) if a[:1].isdigit() else None
        if not n:return
        c,at,o=n;q=[]
        for x in a.split(':'):
            if not NUM.match(x):return
            q.append(int(x[:-1])*2-(x[-1]=='a') if x[-1] in 'ab' else int(x))
        if o and len(q)==2 and 0<q[0]<=len(o):q[1]-=o[q[0]-1]
        return c+''.join('%04d'%x for x in q)
    return code
