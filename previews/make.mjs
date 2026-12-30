/* Makes the pictures that chat apps and social sites show beside a shared link, 1200 by 630, in the site's own fonts and colors.
   Run: node previews/make.mjs            every picture
        node previews/make.mjs shechina   only these
   One for each word in words/build/data/*.json, saved as words/<slug>/preview.jpg, and one for each page in PAGES below.
   Needs Playwright with Chromium on the computer that runs it; the site itself needs neither.
   From another script: import{wordPictures}from'../../previews/make.mjs';await wordPictures(words) with the parsed JSON of each word. */
import fs from 'node:fs';
import{createRequire}from'node:module';
import{pathToFileURL,fileURLToPath}from'node:url';
const root=new URL('../',import.meta.url),W=1200,H=630;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const font=f=>`url(data:font/woff2;base64,${fs.readFileSync(new URL('fonts/'+f,root)).toString('base64')}) format('woff2')`;
const shell=body=>`<!DOCTYPE html><meta charset="utf-8"><style>
@font-face{font-family:F;font-weight:400 700;src:${font('frank-ruhl-libre-hebrew.woff2')};unicode-range:U+0590-05FF,U+FB1D-FB4F}
@font-face{font-family:F;font-weight:400 700;src:${font('frank-ruhl-libre-latin.woff2')};unicode-range:U+0000-00FF,U+2000-206F}
@font-face{font-family:P;font-weight:400 700;src:${font('public-sans-latin.woff2')}}
*{box-sizing:border-box;margin:0}body{width:${W}px;height:${H}px;background:#26344f;color:#fff;font:400 30px/1.35 P;padding:52px 72px 44px;display:flex;flex-direction:column}
.top{display:flex;align-items:center;gap:18px}.mark{width:74px;height:74px}.name{font:700 32px/1.05 F}.name b{display:block;color:#e3b44c;font-size:37px}
.mid{flex:1;display:flex;align-items:center;justify-content:space-between;gap:56px}.txt{flex:1;min-width:0}
.he{font:700 150px/1 F;direction:rtl;width:max-content;color:#fff}.en{font:700 58px/1.1 F;margin-top:10px;color:#e3b44c}.gl{margin-top:14px;color:#dfe3ea;text-wrap:balance}
h1{font:700 68px/1.12 F;text-wrap:balance}
.bars{width:430px;height:270px;display:flex;align-items:flex-end;gap:5px;border-bottom:2px solid #8a94a8;flex:none}.bars i{flex:1;background:#7e9bd1;border-radius:4px 4px 0 0;min-height:3px}.bars .hi{background:#e3b44c}
.ax{display:flex;justify-content:space-between;width:430px;font-size:20px;color:#c3cad8;margin-top:8px}
.foot{display:flex;justify-content:space-between;font-size:25px;color:#c3cad8}.foot b{color:#fff}
.sam{width:470px;flex:none;background:#fbf7ef;color:#2b2420;border-radius:16px;padding:24px 28px;font-size:25px;line-height:1.5}.sam p+p{margin-top:16px}.sam span{border-bottom:4px solid #2d5c9e}.sam .q{border-bottom:4px dotted #a8452c}.sam em{font-style:normal;font-weight:700;font-size:20px;display:block;color:#2d5c9e}.sam .q+em{color:#a8452c}
.sam mark{background:#f2d58e;color:inherit;border-radius:3px;padding:0 2px}
</style><div class="top">${fs.readFileSync(new URL('index.html',root),'utf8').match(/<svg class="mark".*?<\/svg>/)[0]}<div class="name">Mareh Makom<b lang="he">מראה מקום</b></div></div>${body}`;
const foot=l=>`<div class="foot"><span>${l}</span><span>marehmakom.org</span></div>`;
const cen=k=>k?k+(k%100>10&&k%100<14?'th':['th','st','nd','rd'][k%10]||'th')+' c.':'BCE';
const word=w=>{const mx=Math.max(...w.cent.map(c=>c[1])),L=w.cent;
 return shell(`<div class="mid"><div class="txt"><div class="he fit" lang="he">${esc(w.he)}</div><div class="en">${esc(w.en)}</div><p class="gl">${esc(w.gloss)}</p></div><div><div class="bars">${L.map(([k,v])=>`<i${[].concat(w.hi??[]).includes(k)?' class="hi"':''} style="height:${(v/mx*100).toFixed(1)}%"></i>`).join('')}</div><div class="ax"><span>${cen(L[0][0])}</span><span>${cen(L[L.length-1][0])}</span></div></div></div>${foot(`${w.est?'About ':''}<b>${(w.est?Math.round(w.total/1000)*1000:w.total).toLocaleString('en-US')}</b> passages, by century`)}`)};
/* tools with an address of their own, so that a link to one shows what it does. Each small page opens the tool on the home page */
const PAGES={
 /* own: the page is written by hand, so only its picture is made here */
 connect:{own:true,html:()=>shell(`<div class="mid"><div class="txt"><h1>Use Mareh Makom in Claude</h1><p class="gl">Ask about words and quotations across Jewish texts</p></div><div class="sam"><p>How has the word <span lang="he" style="border:0;font-family:F;font-size:31px">שכינה</span> been used over the centuries?</p><p>Which later works quote Leviticus 19:18?</p></div></div>${foot('Free, using Sefaria’s library')}`)},
 check:{hash:'check',title:'Check an AI answer’s sources',desc:'Paste an answer from ChatGPT, Claude or another assistant and see which of its quotations from Jewish texts can be found, which differ, and which can’t.',alt:'Check an AI answer’s sources: one quotation marked found, one marked not found',
  html:()=>shell(`<div class="mid"><div class="txt"><h1>Check an AI answer’s sources</h1><p class="gl">See which quotations can be found, and which can’t</p></div><div class="sam"><p><span>“Justice, justice shall you pursue”</span><em>✓ Found in Deuteronomy 16:20</em></p><p><span class="q">“A person who saves a stranger has planted a garden in heaven”</span><em>? Not found</em></p></div></div>${foot('Free, using Sefaria’s library')}`)},
 trace:{hash:'trace',title:'Trace a passage through Jewish texts',desc:'Paste a quotation and find where it appears across Jewish texts, even when the wording differs, from its earliest source on.',alt:'Trace a passage: a Hebrew quotation with its shared words marked',
  html:()=>shell(`<div class="mid"><div class="txt"><h1>Trace a passage</h1><p class="gl">Paste a quotation and find where it appears, even when the wording differs</p></div><div class="sam" dir="rtl" lang="he" style="font:400 34px/1.45 F"><p><mark>כל המקיים נפש אחת</mark> מישראל <mark>מעלה עליו הכתוב כאילו קיים עולם מלא</mark></p></div></div>${foot('Free, using Sefaria’s library')}`)}};
const page=(k,p)=>`<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(p.title)} · Mareh Makom</title>
<meta name="description" content="${esc(p.desc)}">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Mareh Makom">
<meta property="og:url" content="https://marehmakom.org/${k}/">
<meta property="og:title" content="${esc(p.title)}">
<meta property="og:description" content="${esc(p.desc)}">
<meta property="og:image" content="https://marehmakom.org/${k}/preview.jpg">
<meta property="og:image:width" content="${W}">
<meta property="og:image:height" content="${H}">
<meta property="og:image:alt" content="${esc(p.alt)}">
<meta name="twitter:card" content="summary_large_image">
<script>location.replace('../#${p.hash}')</script>
</head>
<body style="font:18px/1.6 system-ui,sans-serif;max-width:40em;margin:3em auto;padding:0 20px">
<h1>${esc(p.title)}</h1><p>${esc(p.desc)}</p><p><a href="../#${p.hash}">Open it on Mareh Makom</a></p>
</body>
</html>
`;
async function shoot(jobs){
 const{chromium}=createRequire(import.meta.url)('playwright'),b=await chromium.launch(),p=await b.newPage({viewport:{width:W,height:H}});
 try{for(const[html,out]of jobs){await p.setContent(html);await p.evaluate(async()=>{await document.fonts.ready;const f=document.querySelector('.fit');if(f){let s=150;while(f.offsetWidth>f.parentElement.clientWidth&&s>40)f.style.fontSize=(s-=4)+'px'}});
  const over=await p.evaluate(()=>document.documentElement.scrollHeight>innerHeight||document.documentElement.scrollWidth>innerWidth);if(over)throw new Error('Too much text to fit: '+out);
  fs.mkdirSync(new URL('./',out),{recursive:true});await p.screenshot({path:fileURLToPath(out),type:'jpeg',quality:86});console.log(out.pathname.replace(root.pathname,''),Math.round(fs.statSync(out).size/1024)+' KB')}}finally{await b.close()}
}
export const wordPictures=(words,dir=root)=>shoot(words.map(w=>[word(w),new URL(`words/${w.slug}/preview.jpg`,dir)]));
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const only=process.argv.slice(2),want=k=>!only.length||only.includes(k),data=new URL('words/build/data/',root),jobs=[];
 for(const[k,p]of Object.entries(PAGES))if(want(k)){fs.mkdirSync(new URL(k+'/',root),{recursive:true});if(!p.own)fs.writeFileSync(new URL(k+'/index.html',root),page(k,p));jobs.push([p.html(),new URL(k+'/preview.jpg',root)])}
 const words=fs.existsSync(data)?fs.readdirSync(data).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(new URL(f,data),'utf8'))).filter(w=>want(w.slug)):[];
 await shoot(jobs);if(words.length)await wordPictures(words);
}
