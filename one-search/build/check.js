// node check.js OUT : a quick look at a finished index before it goes online
const fs=require('fs/promises'),{openAll}=require('../engine.js'),base=process.argv[2]+'/';
(async()=>{const A=await openAll('',async p=>{try{return new Uint8Array(await fs.readFile(p==='sources.json'?__dirname+'/'+p:base+p))}catch(e){throw Error(e.code==='ENOENT'?'missing file':e.message)}});
let bad=0;const ok=(t,c)=>{console.log(c?'ok  ':'FAIL',t);bad+=!c},all=A.sources.map(s=>s.id),find=(r,s)=>r.hits.find(h=>h.src==='sefaria'&&h.name===s);
const W=Object.fromEntries(all.map(s=>[s,A.engines[s].meta.words/1e6]));ok('words in millions '+JSON.stringify(W),W.sefaria>180&&W.dss>.28&&W.pgp>1.8&&W.mid>145&&W.by>50);
const L=A.engines.mid.meta.linked;ok('matched Geniza pages '+L,L[0]>100000&&L[1]>60000);
const r=await A.search('קול קורא במדבר',{sources:all,spell:true});for(const h of r.hits)if(h.src==='sefaria'){const p=await A.passage('sefaria',h.n);h.name=p.book.t+p.place}
const i=find(r,'Isaiah 40:3');ok('Isaiah 40:3 is linked from later works',i&&i.conn>40);ok('and has its scroll and Geniza copies',i&&i.copies.some(c=>c.src==='dss')&&i.copies.filter(c=>c.link).length>15);
const s=await A.search('שלום',{sources:['sefaria']});ok('a common word, '+s.hits.length+' passages',s.hits.length>30000);
process.exit(bad?1:0)})()
