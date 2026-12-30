"""Puts the finished index and the test page together as one site: python3 site.py OUT SITE

The index goes in a folder named after the build, so a browser never mixes files of two builds and can keep them for good.
Stops if the site would not fit Cloudflare's free plan: 20,000 files, 25 MiB each.
"""
import os,shutil,sys,time
OUT,SITE=sys.argv[1:3];HERE=os.path.dirname(os.path.abspath(__file__));V='v'+time.strftime('%Y%m%d%H%M',time.gmtime())
shutil.rmtree(SITE,ignore_errors=True);os.makedirs(f'{SITE}/{V}')
for s in('sefaria','scrolls','geniza','midrash','benyehuda','inscriptions','english','englishnc','forms'):
    shutil.copytree(f'{OUT}/{s}',f'{SITE}/{V}/{s}',copy_function=os.link if os.environ.get('LINK') else shutil.move)
shutil.copy(HERE+'/sources.json',f'{SITE}/{V}/');shutil.copy(HERE+'/../engine.js',SITE);shutil.copy(HERE+'/site/_headers',SITE)
os.makedirs(SITE+'/fonts')
for f in os.listdir(HERE+'/../../fonts'):
    if f.startswith(('frank-ruhl-libre-','public-sans-')) and f.endswith('.woff2'):shutil.copy(f'{HERE}/../../fonts/{f}',SITE+'/fonts')
page=open(HERE+'/site/index.html',encoding='utf8').read();assert page.count("BASE='data/'")==1
open(SITE+'/index.html','w',encoding='utf8').write(page.replace("BASE='data/'",f"BASE='{V}/'").replace('src="engine.js"',f'src="engine.js?{V}"'))
F=[os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(SITE) for f in fs]
print(len(F),'files,',round(sum(F)/1e9,2),'GB, largest',round(max(F)/1e6,1),'MB');assert len(F)<=20000 and max(F)<25*2**20
