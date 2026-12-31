/* Makes words/<slug>/index.html, words/index.html and ../sitemap.xml from words/build/data/*.json.
   Run: node words/build/build.mjs. The pages are plain HTML, so search engines can read all of it.
   After a person has reviewed a page: node words/build/build.mjs --reviewed <slug> <YYYY-MM-DD> ["who"]. See README.md. */
import fs from 'node:fs';
import {createHash} from 'node:crypto';
const here=new URL('.',import.meta.url),root=new URL('../../',here),site='https://marehmakom.org/';
const W=fs.readdirSync(new URL('data/',here)).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(new URL('data/'+f,here),'utf8')));
/* A review covers the exact words the person read. "text" is a fingerprint of every field in the data file, new ones included,
   leaving out plain numbers and the fields named here, so any later change to the words ends the review. */
const COUNTS=['by','review','cent','undated','total','est','corpora','usual','hi','asOf','iso'];
const print=w=>createHash('sha256').update(JSON.stringify(w,(k,v)=>COUNTS.includes(k)?undefined:typeof v==='number'?0:v)).digest('hex').slice(0,12);
const [flag,slug,date,who="the site’s creator"]=process.argv.slice(2);
if(flag){
 const w=W.find(x=>x.slug===slug);
 if(flag!=='--reviewed'||!w||!/^\d{4}-\d\d-\d\d$/.test(date||'')||isNaN(Date.parse(date)))throw Error('Use: --reviewed <slug> <YYYY-MM-DD> ["who"]');
 w.review={by:who,date,text:print(w)};
 fs.writeFileSync(new URL(`data/${slug}.json`,here),JSON.stringify(w,null,1)+'\n');
}
const rev=w=>w.review&&w.review.text===print(w)?w.review:null;
for(const w of W)if(w.review&&!rev(w))console.warn(`${w.slug}: the text changed after its review, so the page says "not reviewed"`);
const dayOf=d=>new Date(d+'T00:00Z').toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric',timeZone:'UTC'});
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const he=s=>esc(s).replace(/[\u0590-\u05ff]+(?: [\u0590-\u05ff]+)*/g,m=>`<bdi lang="he" dir="rtl">${m}</bdi>`);
const sef=r=>'https://www.sefaria.org/'+encodeURI(r.replace(/ (?=[\d]+[ab]?(:|$))/,'.').replace(/ /g,'_').replace(/:/g,'.'));
const link=s=>he(s).replace(/\[\[(.+?)\]\]/g,(m,r)=>`<a href="${sef(r)}">${r}</a>`);
const n=x=>x.toLocaleString('en-US'),pc=(a,b)=>Math.round(a/b*100);
const EX='&mode=custom&match=exact&flow=near&within=10';
const find=(q,v='')=>`../../#q=${encodeURIComponent(q)}${v}`;
const tot=(w,b)=>{const v=n(w.est?Math.round(w.total/1000)*1000:w.total);return(w.est?'About ':'')+(b?`<b>${v}</b>`:v)};
const ord=k=>k+(k%100>10&&k%100<14?'th':['th','st','nd','rd'][k%10]||'th');
const mark=fs.readFileSync(new URL('index.html',root),'utf8').match(/<svg class="mark".*?<\/svg>/)[0];
const css=fs.readFileSync(new URL('words.css',here),'utf8').trim();
const page=(up,path,title,desc,ld,body,pic='preview.png',alt='Mareh Makom: explore a word or phrase across Jewish history')=>`<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${site}${path}">
<link rel="icon" href="${up}favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="${up}apple-touch-icon.png">
<meta name="theme-color" content="#26344f">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Mareh Makom">
<meta property="og:url" content="${site}${path}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(desc)}">
<meta property="og:image" content="${site}${pic}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="${esc(alt)}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">${JSON.stringify(ld)}</script>
<style>
${css.replaceAll('../../',up)}
</style>
</head>
<body>
<header><div class="wrap"><a class="logo" href="${up}">${mark}<span class="lname"><span>Mareh Makom</span><span lang="he" dir="rtl">מראה מקום</span></span></a><a class="hs" href="${up}">Search any word</a></div></header>
<main class="wrap">
${body}
</main>
<footer><div class="wrap"><a href="${up}words/">All word pages</a> · <a href="${up}#about">About</a> · Powered by Sefaria · <a href="https://powered-by.sefaria.org/projects/219-mahre-makom">Listed in the Powered by Sefaria gallery</a>. An independent project, not run by Sefaria.<br>© 2026 Seven Species LLC</div></footer>
<script>if(location.hostname==='marehmakom.org'){let off=false;try{off=localStorage.getItem('umami.disabled')==='1'}catch(e){}if(!off){const s=document.createElement('script');s.defer=true;s.src='https://cloud.umami.is/script.js';s.dataset.websiteId='e3309b73-1b75-4065-a1d1-46c5024966a0';s.dataset.domains='marehmakom.org';s.dataset.excludeHash='true';s.dataset.excludeSearch='true';s.dataset.doNotTrack='true';document.head.append(s)}}</script>
</body>
</html>
`;
const cn=k=>k?ord(k)+' century':'Before the 1st century';
function word(w){
 const mx=Math.max(...w.cent.map(c=>c[1])),cs=w.corpora.slice(0,7),cm=cs[0][1],rest=w.corpora.length-7;
 const others=W.filter(x=>x!==w),hi=[].concat(w.hi??[]),x=w.exact?EX:'',px=w.phrExact?EX:'',us=cs.some(([k])=>w.usual[k]);
 return page('../../',`words/${w.slug}/`,w.title,w.description,{'@context':'https://schema.org','@type':'BreadcrumbList',itemListElement:[['Mareh Makom',''],['Words','words/'],[w.en,`words/${w.slug}/`]].map(([name,p],i)=>({'@type':'ListItem',position:i+1,name,item:site+p}))},
`<nav aria-label="Breadcrumb" class="crumb"><a href="../../">Mareh Makom</a> › <a href="../">Words</a> › ${esc(w.en)}</nav>
<h1><bdi lang="he" dir="rtl">${w.he}</bdi> <span>${esc(w.en)}</span></h1>
<p class="gloss">${esc(w.gloss)}</p>
<p class="also">${esc(w.also)}</p>
<p class="ai">${rev(w)?`<a class="rv" href="../../#ai">Written by AI, reviewed</a> Claude, an AI model, wrote the explanations on this page. Reviewed by ${esc(rev(w).by)} on ${dayOf(rev(w).date)}.`:`<a href="../../#ai">Written by AI, not reviewed</a> Claude, an AI model, wrote the explanations on this page. No person has reviewed them.`} The passages and counts come from Sefaria.</p>
<div class="intro">${w.intro.map(p=>`<p>${link(p)}</p>`).join('')}</div>
<div class="go"><p>${tot(w,1)} passages in Sefaria’s library match this word</p><div><a class="btn pri" href="${find(w.q,x)}">Read the passages</a><a class="btn" href="${find(w.q,x+'&view=visual')}">See all the charts</a></div></div>
<section><h2>What stands out</h2><div class="found">${w.found.map(([t,p])=>`<div><h3>${esc(t)}</h3><p>${link(p)}</p></div>`).join('')}</div></section>
<section class="card"><h2>When it appears</h2>
<p class="note">Each bar is a century. Taller bars mean more passages in books written then.${hi.length?` The red ${hi.length>1?'bars are':'bar is'} unusually high for a word this common.`:''}</p>
<div class="cols" role="img" aria-label="Passages by century, from ${n(w.cent[0][1])} before the 1st century to a peak of ${n(mx)}. The numbers are in the table below.">${w.cent.map(([k,v])=>`<div title="${cn(k)}: ${n(v)} passages"${hi.includes(k)?' class="hi"':''}><i style="--h:${(v/mx).toFixed(4)}">${hi.includes(k)&&v>=(w.cent[k-1]?.[1]||0)&&v>=(w.cent[k+1]?.[1]||0)?`<em>${n(v)}</em>`:v===mx?`<em class="pk">${n(v)}</em>`:''}</i><span>${k===0?'BCE':[5,10,16,21].includes(k)?ord(k):''}</span></div>`).join('')}</div>
<p>${esc(w.centNote)}</p>
<details><summary>See the numbers</summary><table><tr><th scope="col">Written in</th><th scope="col">Passages</th></tr>${w.cent.map(([k,v])=>`<tr><td>${cn(k)}</td><td>${n(v)}</td></tr>`).join('')}<tr><td>No date in Sefaria</td><td>${n(w.undated)}</td></tr></table></details></section>
<section class="card"><h2>Which books use it most</h2>
<p class="note">Each bar is a group of books. Longer bars mean more passages.</p>
<ul class="bars">${cs.map(([k,v])=>`<li><span>${esc(k)}</span><i style="--w:${(v/cm*100).toFixed(1)}%"></i><em>${n(v)} <small>${pc(v,w.total)}%${w.usual[k]?`, usually ${w.usual[k]}%`:''}</small></em></li>`).join('')}</ul>${rest>0?`<p class="note">${rest} smaller groups have the other ${n(w.total-cs.reduce((a,b)=>a+b[1],0))} passages.${us?' “Usually” is the typical share for a word about this common, shown where this word is far from it.':''}</p>`:''}</section>
<section><h2>Common phrases</h2><ul class="phr">${w.phrases.map(([h,t,c])=>`<li><a href="${find('"'+h+'"',px)}" lang="he" dir="rtl">${h}</a><p>${esc(t)}</p><small>${n(c)} passages</small></li>`).join('')}</ul></section>
<section><h2>Most taught today</h2><p class="note">The passages with this word that appear in the most public source sheets on Sefaria.</p><ol class="tau">${w.taught.map(([r,t,c])=>`<li><a href="${sef(r)}">${esc(r)}</a><p>${esc(t)}</p><small>${n(c)} source sheets</small></li>`).join('')}</ol></section>
<section class="how"><h2>How this was counted</h2><p>The counts come from Sefaria’s search on ${w.asOf}, ${w.exact?'for the word as written, ignoring vowels':'ignoring vowels and prefixes'}. Each passage counts once, however many editions have it. ${esc(w.counted)} Dates are when Sefaria says each book was written, and some are debated. The numbers can change as Sefaria adds texts. <a href="../../#numbers">More about the numbers</a></p></section>
${others.length?`<section><h2>More words</h2><p class="more">${others.map(x=>`<a href="../${x.slug}/"><bdi lang="he" dir="rtl">${x.he}</bdi> ${esc(x.en)}</a>`).join('')}</p></section>`:''}
<div class="go end"><p>Trace any word or phrase the same way</p><div><a class="btn pri" href="../../">Search Mareh Makom</a></div></div>`,`words/${w.slug}/preview.jpg`,`${w.he}, ${w.en}: ${w.gloss}. Passages by century, ${tot(w).toLowerCase()} in all`)}
for(const w of W){fs.mkdirSync(new URL(`words/${w.slug}/`,root),{recursive:true});fs.writeFileSync(new URL(`words/${w.slug}/index.html`,root),word(w))}
fs.writeFileSync(new URL('words/index.html',root),page('../','words/','Hebrew words through Jewish history · Mareh Makom','Short guides to Hebrew words: what each one means, when it appears across Jewish texts, and which books use it most.',{'@context':'https://schema.org','@type':'CollectionPage',name:'Hebrew words through Jewish history',url:site+'words/'},
`<nav aria-label="Breadcrumb" class="crumb"><a href="../">Mareh Makom</a> › Words</nav><h1><span>Hebrew words through Jewish history</span></h1><p class="ai">${W.some(rev)?"":`<a href="../#ai">Written by AI, not reviewed</a> `}Claude, an AI model, wrote the explanations on these pages. ${W.some(rev)?"The ones marked “Reviewed” have been reviewed by a person, named on the page.":"No person has reviewed them yet."} The passages and counts come from Sefaria.</p><ul class="phr">${W.map(w=>`<li><a href="${w.slug}/" lang="he" dir="rtl">${w.he}</a><p><a class="en" href="${w.slug}/">${esc(w.en)}</a> ${esc(w.gloss)}${rev(w)?' <b class="rv">Reviewed</b>':''}</p><small>${tot(w)} passages</small></li>`).join('')}</ul>`));
/* the sitemap's other pages are kept as they are */
const day=W.map(w=>w.iso).sort().pop(),sm=new URL('sitemap.xml',root),old=fs.readFileSync(sm,'utf8').split('\n').filter(l=>!l.includes(site+'words/'));
old.splice(old.indexOf('</urlset>'),0,...[['words/',day],...W.map(w=>[`words/${w.slug}/`,w.iso])].map(([p,d])=>`  <url><loc>${site}${p}</loc><lastmod>${d}</lastmod></url>`));
fs.writeFileSync(sm,old.join('\n'));
console.log(W.length+' word pages');
