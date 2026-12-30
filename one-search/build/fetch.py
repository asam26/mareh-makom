"""Downloads the texts for build.py

  python3 fetch.py SOURCES [limit]     Sefaria, Dicta and Ben-Yehuda, for the demo
  python3 fetch.py SOURCES index       Sefaria with its table of contents, Ben-Yehuda and the computer-read Geniza, for the index

Sefaria: every Hebrew edition whose own file says public domain, CC0, CC BY or CC BY-SA.
Others (non-commercial, unknown or blank licenses) are skipped. About 6 GB in all.
Run again any time: files already there are kept, so delete SOURCES to refresh.
"""
import json,os,re,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote,unquote
S=sys.argv[1];INDEX=sys.argv[2:]==['index'];LIMIT=int(sys.argv[2]) if len(sys.argv)>2 and not INDEX else None
GENIZA='https://zenodo.org/api/records/17734473/files/MiDRASH_Geniza_Transcriptions_0.8.txt.zip/content'
OPEN={'Public Domain','PD','CC0','CC-BY','CC-BY-SA'}
for d in('ov','all','by','schemas'):os.makedirs(os.path.join(S,d),exist_ok=True)
def get(url,path=None,part=None):
    p=path and os.path.join(S,path)
    if p and os.path.exists(p):return None
    for k in range(5):
        try:
            r=urllib.request.Request(quote(unquote(url),safe=':/?=&'),headers={'User-Agent':'text-fetch/1.0',**({'Range':f'bytes=0-{part}'} if part else {})})
            b=urllib.request.urlopen(r,timeout=120).read();break
        except Exception as e:
            if k==4 or getattr(e,'code',0)==404:raise
            time.sleep(3*2**k)
    if not p:return b
    open(p+'.part','wb').write(b);os.replace(p+'.part',p)
def field(s,k):
    m=re.search(rf'"{k}": "([^"]*)"',s);return m[1] if m else ''
def edition(a,lang='he',ok=OPEN):
    i,x=a
    try:s=get(x['json_url'],part=1999).decode('utf8','ignore')
    except urllib.error.HTTPError as e:   # a few listed editions have no file
        if e.code==404:return None
        raise
    lic=field(s,'license')
    if lic not in ok or field(s,'actualLanguage') not in(lang,''):return None
    get(x['json_url'],f'ov/{i}.json');return [i,x['title'],x['versionTitle'],lic]
def english(a):return edition(a,'en',OPEN|{'CC-BY-NC','CC-BY-NC-SA'})
if __name__=='__main__':
    get('https://raw.githubusercontent.com/Sefaria/Sefaria-Export/master/books.json','b.json')
    get('https://raw.githubusercontent.com/Dicta-Israel-Center-for-Text-Analysis/Dicta-Library-Download/main/books.json','db.json')
    L=lambda n:json.load(open(os.path.join(S,n),encoding='utf8'))
    E=[(i,x) for i,x in enumerate(L('b.json')['books']) if x['language']=='Hebrew' and x['versionTitle']!='merged'][:LIMIT]
    with ThreadPoolExecutor(24) as t:
        ok=[r for r in t.map(edition,E) if r];json.dump(ok,open(os.path.join(S,'open.json'),'w'));print(len(ok),'of',len(E),'Hebrew editions are open')
    def ben_yehuda():
        for n in range(1,11)[:LIMIT]:get(f'https://huggingface.co/datasets/NHLOCAL/project-ben-yehuda/resolve/main/data/pby_dataset-part-{n:05}.parquet',f'by/p{n:02}')
    if INDEX:
        ben_yehuda()
        import sources;D=L('db.json')
        with ThreadPoolExecutor(8) as t:list(t.map(lambda a:get(a[1]['textFileURL'],f'all/{a[0]}.zip'),[(i,D[i]) for i in sources.dicta(D)]))
        E=[(i,x) for i,x in enumerate(L('b.json')['books']) if x['language']=='English' and x['versionTitle']!='merged']
        with ThreadPoolExecutor(24) as t:en=[r for r in t.map(english,E) if r];json.dump(en,open(os.path.join(S,'english.json'),'w'))
        print(len(en),'of',len(E),'English translations are open');assert len(en)>2000
        if not os.path.exists(S+'/iip'):   # Inscriptions of Israel/Palestine
            import subprocess,shutil
            subprocess.run(['git','clone','-q','--depth','1','https://github.com/Brown-University-Library/iip-texts',S+'/iip-texts'],check=True,env={**os.environ,'GIT_LFS_SKIP_SMUDGE':'1'})
            shutil.copytree(S+'/iip-texts/epidoc-files',S+'/iip');shutil.rmtree(S+'/iip-texts')
        get('https://www.sefaria.org/api/index','index.json')
        P=[s['path'] for s in L('b.json')['special_files'] if s['path'].startswith('schemas/')]
        def outline(p):
            try:get('https://storage.googleapis.com/sefaria-export/'+p.replace('?','%3F'),p);return 1
            except Exception:return 0
        with ThreadPoolExecutor(24) as t:n=sum(t.map(outline,P))
        print(n,'of',len(P),'book outlines')
        assert len(ok)>5000 and n>.98*len(P),'too many files are missing'
        if not os.path.exists(S+'/Transcriptions.txt'):
            import zipfile
            get(GENIZA,'geniza.zip')
            with zipfile.ZipFile(S+'/geniza.zip') as z:
                n=[x for x in z.namelist() if x.endswith('.txt') and not x.startswith('__MACOSX')];assert len(n)==1,n
                with z.open(n[0]) as a,open(S+'/Transcriptions.txt','wb') as b:
                    while c:=a.read(1<<24):b.write(c)
            os.remove(S+'/geniza.zip')
        sys.exit()
    with ThreadPoolExecutor(4) as t:list(t.map(lambda a:get(a[1]['textFileURL'],f'all/{a[0]}.zip'),list(enumerate(L('db.json')))[:LIMIT]))
    ben_yehuda()
