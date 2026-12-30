"""Puts the finished index and the test page together as one site: python3 site.py OUT SITE SITE2 ADDRESS2

The index goes in a folder named after the build, so a browser never mixes files of two builds and can keep them for good.
Sources marked "site":2 in sources.json go to SITE2, a second free site at ADDRESS2, because one site can't hold them all.
Stops if a site would not fit Cloudflare's free plan: 20,000 files, 25 MiB each.
"""
import json,os,shutil,sys,time
OUT,SITE,SITE2,URL2=sys.argv[1:5];HERE=os.path.dirname(os.path.abspath(__file__));V='v'+time.strftime('%Y%m%d%H%M',time.gmtime())
S=json.load(open(HERE+'/sources.json',encoding='utf8'))
for d in(SITE,SITE2):shutil.rmtree(d,ignore_errors=True);os.makedirs(f'{d}/{V}')
for s,d in[(s['folder'],SITE2 if s.get('site')==2 else SITE) for s in S]+[('forms',SITE)]:
    shutil.copytree(f'{OUT}/{s}',f'{d}/{V}/{s}',copy_function=os.link if os.environ.get('LINK') else shutil.move)
for s in S:
    if s.pop('site',0)==2:s['folder']=f"{URL2.rstrip('/')}/{V}/{s['folder']}"
json.dump(S,open(f'{SITE}/{V}/sources.json','w',encoding='utf8'),ensure_ascii=False)
# without a 404 page Cloudflare answers every missing file with the front page, and the search expects a real "not found"
for d in(SITE,SITE2):open(d+'/404.html','w').write('<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><title>Not found</title><p>Not found. <a href="https://marehmakom.org/">Mareh Makom</a>')
open(SITE2+'/index.html','w').write('<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta name="robots" content="noindex"><title>Search files</title><p>Files for the test search of <a href="https://marehmakom.org/">Mareh Makom</a>. Texts: <a href="https://library.dicta.org.il">Dicta library</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.')
shutil.copy(HERE+'/site/_headers',SITE2)
# where the newest index is, for marehmakom.org
json.dump({'v':V},open(SITE+'/now.json','w'))
shutil.copy(HERE+'/../engine.js',SITE);shutil.copy(HERE+'/site/_headers',SITE)
os.makedirs(SITE+'/fonts')
for f in os.listdir(HERE+'/../../fonts'):
    if f.startswith(('frank-ruhl-libre-','public-sans-')) and f.endswith('.woff2'):shutil.copy(f'{HERE}/../../fonts/{f}',SITE+'/fonts')
page=open(HERE+'/site/index.html',encoding='utf8').read();assert page.count("BASE='data/'")==1
open(SITE+'/index.html','w',encoding='utf8').write(page.replace("BASE='data/'",f"BASE='{V}/'").replace('src="engine.js"',f'src="engine.js?{V}"'))
for w in(SITE,SITE2):
    F=[os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(w) for f in fs]
    print(len(F),'files,',round(sum(F)/1e9,2),'GB, largest',round(max(F)/1e6,1),'MB');assert len(F)<=20000 and max(F)<25*2**20
