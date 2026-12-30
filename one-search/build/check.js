// node check.js OUT : a quick look at a finished index before it goes online. node check.js https://... : the same once it is online
const fs=require('fs/promises'),{openAll,mark}=require('../engine.js'),base=process.argv[2].replace(/\/$/,'')+'/',live=/^http/.test(base);
(async()=>{const at=live&&base+(await(await fetch(base)).text()).match(/BASE='(v\d+\/)'/)[1];
const A=await openAll('',async p=>{if(live){const r=await fetch(/^https:/.test(p)?p:at+p);if(!r.ok)throw Error(r.status===404?'missing file':'network '+r.status);return new Uint8Array(await r.arrayBuffer())}try{return new Uint8Array(await fs.readFile(p==='sources.json'?__dirname+'/'+p:base+p))}catch(e){throw Error(e.code==='ENOENT'?'missing file':e.message)}});
let bad=0;const ok=(t,c)=>{console.log(c?'ok  ':'FAIL',t);bad+=!c},all=A.sources.map(s=>s.id),find=(r,s)=>r.hits.find(h=>h.src==='sefaria'&&h.name===s);
const W=Object.fromEntries(all.map(s=>[s,A.engines[s].meta.words/1e6]));ok('words in millions '+JSON.stringify(W),W.sefaria>180&&W.dss>.28&&W.pgp>1.8&&W.mid>145&&W.by>50&&W.dicta>150&&W.iip>.02&&W.en>20&&W.ennc>15);
const L=A.engines.mid.meta.linked;ok('matched Geniza pages '+L,L[0]>100000&&L[1]>60000);
const r=await A.search('קול קורא במדבר',{sources:all,spell:true});for(const h of r.hits)if(h.src==='sefaria'){const p=await A.passage('sefaria',h.n);h.name=p.book.t+p.place}
const i=find(r,'Isaiah 40:3');ok('Isaiah 40:3 is linked from later works',i&&i.conn>40);ok('and has its scroll and Geniza copies',i&&i.copies.some(c=>c.src==='dss')&&i.copies.filter(c=>c.link).length>15);
const s=await A.search('שלום',{sources:['sefaria']});ok('a common word, '+s.hits.length+' passages',s.hits.length>30000);
const f=await A.forms('תלמיד'),g=await A.forms('חסד');ok('other forms of תלמיד: '+f.slice(0,6).join(' '),f.includes('תלמידים')&&f.includes('תלמידי')&&!g.includes('חסיד')&&!g.includes('חסידים'));
const one=await A.search('תלמיד',{sources:['sefaria']}),more=await A.search('תלמיד',{sources:['sefaria'],also:{תלמיד:f}});ok(`they find more: ${one.hits.length}, ${more.hits.length}`,more.hits.length>one.hits.length*1.5);
const e=await A.search('walk humbly',{});for(const h of e.hits)if(h.src!=='iip'){const p=await A.passage(h.src,h.n);h.name=p.book.t+p.place}ok('English: walk humbly is in Micah 6:8, with its connections',e.hits.some(h=>h.name==='Micah 6:8'&&h.conn>0));
const x=await A.search('שלום על ישראל',{sources:['iip']}),y=await A.search('χαιρε',{});ok(`inscriptions: ${x.hits.length} Hebrew, ${y.hits.length} Greek`,x.hits.length>3&&y.hits.length>3);
const d=await A.search('ביקור חולים',{});ok('Dicta: ביקור חולים '+d.count.dicta+', '+d.hits.filter(h=>h.src==='sefaria'&&h.copies.some(c=>c.src==='dicta')).length+' joined to Sefaria',d.count.dicta>100&&d.hits.some(h=>h.src==='sefaria'&&h.copies.some(c=>c.src==='dicta')));
/* the word marked in a result must be the word searched for */
for(const id of['sefaria','dss','pgp','mid','by','dicta']){const E=A.engines[id],h=(await E.search('ישראל',{exact:true})).hits.slice(0,60);let n=0;for(const x of h){const p=await E.passage(x.n);n+=mark(p.text,x.at,E.meta.tokens,E.meta.latin).filter(m=>m[1]).every(m=>m[0].replace(/[^א-ת]/g,'')==='ישראל')}ok(`${id}: right word marked in ${n} of ${h.length}`,h.length>20&&n===h.length)}
if(live){const n=await fetch(base+'now.json'),j=await n.json(),two=A.sources.find(s=>s.id==='dicta').folder;ok('now.json points to this build',at.endsWith('/'+j.v+'/'));
 for(const u of[base+'now.json',at+'sefaria/c/0.bin',two+'/meta.json'])ok('other sites may read '+u,(await fetch(u)).headers.get('access-control-allow-origin')==='*');ok('a missing file is a real 404',(await fetch(at+'none.bin')).status===404)}
process.exit(bad?1:0)})()
