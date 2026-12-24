"""Downloads the texts for build.py: python3 fetch.py SOURCES [limit]

Sefaria: every Hebrew edition whose own file says public domain, CC0, CC BY or CC BY-SA.
Others (non-commercial, unknown or blank licenses) are skipped. About 6 GB in all.
Run again any time: files already there are kept, so delete SOURCES to refresh.
"""
import json,os,re,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote,unquote
S=sys.argv[1];LIMIT=int(sys.argv[2]) if len(sys.argv)>2 else None
OPEN={'Public Domain','PD','CC0','CC-BY','CC-BY-SA'}
for d in('ov','all','by'):os.makedirs(os.path.join(S,d),exist_ok=True)
def get(url,path=None,part=None):
    p=path and os.path.join(S,path)
    if p and os.path.exists(p):return None
    for k in range(5):
        try:
            r=urllib.request.Request(quote(unquote(url),safe=':/?=&'),headers={'User-Agent':'text-fetch/1.0',**({'Range':f'bytes=0-{part}'} if part else {})})
            b=urllib.request.urlopen(r,timeout=120).read();break
        except Exception:
            if k==4:raise
            time.sleep(3*2**k)
    if not p:return b
    open(p+'.part','wb').write(b);os.replace(p+'.part',p)
def field(s,k):
    m=re.search(rf'"{k}": "([^"]*)"',s);return m[1] if m else ''
def edition(a):
    i,x=a;s=get(x['json_url'],part=1999).decode('utf8','ignore');lic=field(s,'license')
    if lic not in OPEN or field(s,'actualLanguage') not in('he',''):return None
    get(x['json_url'],f'ov/{i}.json');return [i,x['title'],x['versionTitle'],lic]
if __name__=='__main__':
    get('https://raw.githubusercontent.com/Sefaria/Sefaria-Export/master/books.json','b.json')
    get('https://raw.githubusercontent.com/Dicta-Israel-Center-for-Text-Analysis/Dicta-Library-Download/main/books.json','db.json')
    L=lambda n:json.load(open(os.path.join(S,n),encoding='utf8'))
    E=[(i,x) for i,x in enumerate(L('b.json')['books']) if x['language']=='Hebrew' and x['versionTitle']!='merged'][:LIMIT]
    with ThreadPoolExecutor(24) as t:
        ok=[r for r in t.map(edition,E) if r];json.dump(ok,open(os.path.join(S,'open.json'),'w'));print(len(ok),'of',len(E),'Hebrew editions are open')
    with ThreadPoolExecutor(4) as t:list(t.map(lambda a:get(a[1]['textFileURL'],f'all/{a[0]}.zip'),list(enumerate(L('db.json')))[:LIMIT]))
    for n in range(1,11)[:LIMIT]:get(f'https://huggingface.co/datasets/NHLOCAL/project-ben-yehuda/resolve/main/data/pby_dataset-part-{n:05}.parquet',f'by/p{n:02}')
