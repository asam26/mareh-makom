/* Combined search over ready-made files (see build/build.py). Works in the browser and in Node.
   One source:  const E=await openSearch(base,fetchBytes); const r=await E.search(words,{mode,exact,near}); await E.passage(n)
   All sources: const A=await openAll(base,fetchBytes); const r=await A.search(words,{mode,exact,near,sources,filled}); see openAll below */
(root=>{
const PRE=['','ה','ו','ב','ל','מ','ש','כ','וה','וב','ול','ומ','וש','וכ','שה','שב','של','כש','מה','ומה','ושה','וכש','שמ','ד','וד','דה'];
const bare=w=>w.replace(/[^א-ת]/g,'');
/* English, Latin and Greek words: small letters, no accents, no 's. The same as LATIN and plain in build/sources.py */
const LAT='A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u1e00-\u1eff\u0370-\u03ff\u1f00-\u1fff',LATIN=`[${LAT}][${LAT}\u0300-\u036f]*(?:['’][${LAT}\u0300-\u036f]+)*`;
const plain=w=>w.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/’/g,"'").replace(/[ςϲ]/g,'σ').replace(/'s$/,'').replace(/'/g,'');
const isHe=w=>/[א-ת]/.test(w),WORDS=new RegExp(`[א-ת](?:[\u0591-\u05c7"'״׳]*[א-ת])*|${LATIN}`,'g');
const splitWords=s=>(s.replace(/\u05be/g,' ').match(WORDS)||[]).map(w=>isHe(w)?bare(w):plain(w)).filter(Boolean);
/* the plural or singular of an English word. Guesses that are no word find nothing */
const ODD=[['man','men'],['woman','women'],['child','children'],['foot','feet'],['tooth','teeth'],['ox','oxen'],['brother','brethren','brothers'],['wife','wives'],['life','lives'],['thief','thieves'],['loaf','loaves'],['calf','calves'],['half','halves'],['leaf','leaves'],['sheaf','sheaves'],['self','selves'],['wolf','wolves'],['knife','knives'],['staff','staves','staffs']];
const plurals=w=>{const o=ODD.find(x=>x.includes(w));if(o)return o.filter(x=>x!==w);if(w.length<3||/[^a-z]/.test(w))return[];
 if(/[^aeiou]ies$/.test(w)&&w.length>4)return[w.slice(0,-3)+'y'];if(/(ss|sh|ch|x|zz)es$/.test(w))return[w.slice(0,-2)];if(/[^sui]s$/.test(w)&&w.length>3)return[w.slice(0,-1)];
 if(/s$/.test(w))return/(ss|us)$/.test(w)?[w+'es']:/is$/.test(w)&&w.length>4?[w.slice(0,-2)+'es']:[];return[/[^aeiou]y$/.test(w)?w.slice(0,-1)+'ies':/(sh|ch|x|z)$/.test(w)?w+'es':w+'s']};
const CRC=Array.from({length:256},(_,n)=>{for(let k=0;k<8;k++)n=n&1?0xEDB88320^(n>>>1):n>>>1;return n>>>0});
const crc=s=>{let c=~0;for(const b of new TextEncoder().encode(s))c=CRC[(c^b)&255]^(c>>>8);return~c>>>0};
const gunzip=async b=>b[0]!==31||b[1]!==139?b:new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
async function openSearch(base,get){
 get=get||(async p=>{const r=await fetch(base+p);if(!r.ok)throw Error(r.status===404?'missing file':'network');return new Uint8Array(await r.arrayBuffer())});
 const M=JSON.parse(new TextDecoder().decode(await get('meta.json'))),B=M.books,T=M.texts;
 const cache=new Map(),stat={bytes:0,files:0};
 const file=(p,f)=>{let v=cache.get(p);if(!v){v=get(p).then(async b=>{stat.bytes+=b.length;stat.files++;return f(await gunzip(b))});v.catch(()=>cache.delete(p));cache.set(p,v);if(cache.size>400)cache.delete(cache.keys().next().value)}return v};
 const find=(n,at,len)=>{let a=0,b=len-1;while(a<b){const m=(a+b+1)>>1;if(at(m)<=n)a=m;else b=m-1}return a};
 const live=B.map((b,i)=>i).filter(i=>(i+1<B.length?B[i+1].first:M.passages)>B[i].first);
 const book=n=>B[live[find(n,i=>B[live[i]].first,live.length)]];

 /* the Bible, Mishnah and Talmud themselves come before later books that match equally well */
 const core=b=>(b.s==='S'||b.s==='E')&&['Tanakh','Mishnah','Talmud'].includes(b.k)&&!b.t.includes(' on ');
 /* extra numbers for each passage, when this source has them: conn (later works that link to it), x (Sefaria passage + 1 that it is a copy of), y (year) */
 const cols=M.cols||[],num=(v,k,n)=>v.cols[k]?v.cols[k].getUint32(4*(n&65535),true):0;
 /* one word file -> {head, body} */
 const none=M.empty&&new Set(M.empty),nothing={head:{},body:new Uint8Array()};   /* numbers with no word file */
 const wordFile=async k=>none&&none.has(k)?nothing:file(`i/${k}.bin`,b=>{const h=new DataView(b.buffer,b.byteOffset).getUint32(0,true);return{head:JSON.parse(new TextDecoder().decode(b.subarray(4,4+h))),body:b.subarray(4+h)}}).catch(e=>{if(!none&&e.message==='missing file')return nothing;throw e});
 /* positions of one written word: passage*65536+position, in order */
 const decode=(b,out,lost)=>{let i=0,doc=0;const v=()=>{let r=0,s=0,x;do{x=b[i++];r+=(x&127)*2**s;s+=7}while(x&128);return r};while(i<b.length){doc+=v();let n=v(),p=0;while(n--){p+=v();if(!lost)out.push(doc*65536+p);else{const x=doc*65536+(p>>1);out.push(x);if(p&1)lost.add(x)}}}};
 /* the same word written without some of its inner vav and yod, as the Bible often does: תרדוף, תרדף */
 const spellings=w=>{let S=[w];for(let i=w.length-2;i>0;i--)if((w[i]==='ו'||w[i]==='י')&&S.length<16)S=S.concat(S.map(x=>x.slice(0,i)+x.slice(i+1)));return[...new Set(S)].filter(x=>x===w||x.length>2)};
 /* also: other forms of the word to count with it. by: how often each of them occurs */
 async function term(q,exact,spell,also=[]){
  const F=new Map(),from=new Map();for(const v of[...spell?spellings(q):[q],...also])for(const p of exact||!isHe(v)?['']:PRE){const w=p+v,k=crc(w.slice(-3))%M.files;if(!from.has(w))from.set(w,also.includes(v)?v:q);(F.get(k)||F.set(k,new Set).get(k)).add(w)}
  const out=[],forms={},by={},lost=M.filled?new Set():null;
  await Promise.all([...F].map(async([k,ws])=>{const f=await wordFile(k);for(const w of ws){const h=Object.hasOwn(f.head,w)&&f.head[w];if(!h)continue;const b=typeof h[0]==='string'?await file(`w/${h[0]}.bin`,x=>x):f.body.subarray(h[0],h[0]+h[1]);forms[w]=h[2];by[from.get(w)]=(by[from.get(w)]||0)+h[2];decode(b,out,lost)}}));
  const a=Float64Array.from(out);if(Object.keys(forms).length>1)a.sort();return{a,forms,by,lost}}
 const docs=a=>{const d=new Map();for(const x of a){const n=Math.floor(x/65536),e=d.get(n);if(e)e.push(x%65536);else d.set(n,[x%65536])}return d};
 const blocks=k=>file(`d/${k}.bin`,b=>{const v=new DataView(b.buffer,b.byteOffset,b.byteLength),m=v.getUint32(0,true),h=cols.length?8:4,s=h+m+(4-m%4)%4,c=cols.length?v.getUint32(4,true):(b.length-s)/8,copy=new Map(),C={};cols.forEach((k,i)=>C[k]=new DataView(b.buffer,b.byteOffset+s+8*c+4*m*i,4*m));for(let i=0;i<c;i++)copy.set(v.getUint32(s+4*i,true),v.getUint32(s+4*(c+i),true));return{len:b.subarray(h,h+m),copy,cols:C}});
 /* mode: phrase | near | all.  Returns hits {n, at:[[from,to]...], score, copies:[n...]}; copies are folded under the passage they repeat */
 async function search(q,o={}){
  const t0=Date.now(),w=splitWords(q);
  /* English only in the translations, Hebrew only elsewhere; the inscriptions have both */
  if(!w.length||M.tokens!==2&&w.some(x=>isHe(x)===!!M.latin))return{hits:[],folded:0,words:w,forms:w.map(()=>({})),by:{},ms:0};
  const uniq=[...new Set(w)],TT=new Map(await Promise.all(uniq.map(async x=>[x,await term(x,o.exact,o.spell,o.also&&o.also[x]||[])]))),L=w.map(x=>TT.get(x).a),near=o.near||10;
  const H=new Map();
  if(w.length===1||(o.mode||'phrase')==='phrase'){
   let S=L[0];for(let k=1;k<L.length&&S.length;k++){const b=L[k],r=[];let j=0;for(const x of S){while(j<b.length&&b[j]<x+k)j++;if(b[j]===x+k&&Math.floor(b[j]/65536)===Math.floor(x/65536))r.push(x)}S=r}
   for(const[n,p]of docs(S))H.set(n,p.map(x=>[x,x+w.length-1]));
  }else{
   const D=L.map(docs).sort((a,b)=>a.size-b.size);
   for(const[n]of D[0]){if(!D.every(d=>d.has(n)))continue;
    const P=D.map(d=>d.get(n));
    if(o.mode==='all'){H.set(n,P.map(p=>[p[0],p[0]]));continue}
    /* smallest window holding every word, counting a repeated word twice */
    const ev=P.flatMap((p,k)=>p.map(x=>[x,k])).sort((a,b)=>a[0]-b[0]),need=new Map(),c=new Map();let got=0,s=0,best=null;P.forEach((_,k)=>need.set(k,1));
    for(let e=0;e<ev.length;e++){const k=ev[e][1];c.set(k,(c.get(k)||0)+1);if(c.get(k)===1)got++;while(got===need.size){const span=ev[e][0]-ev[s][0];if(!best||span<best[0])best=[span,ev.slice(s,e+1)];const z=ev[s++][1];c.set(z,c.get(z)-1);if(!c.get(z))got--}}
    if(best&&best[0]<=near+w.length-1){const at=[];const seen=new Set();for(const[x,k]of best[1])if(!seen.has(k)){seen.add(k);at.push([x,x])}if(new Set(at.map(a=>a[0])).size>=w.length)H.set(n,at)}
   }}
  const FL=new Set(M.filled?[...TT.values()].flatMap(t=>[...t.lost]):[]);
  const K=new Set();for(const n of H.keys())K.add(n>>>16);const bl=new Map(await Promise.all([...K].map(async k=>[k,await blocks(k)])));
  const hits=new Map();for(const[n,at]of H){const len=Math.max(40,bl.get(n>>>16).len[n&65535]),tf=o.mode==='all'?1:at.length;const v=bl.get(n>>>16);hits.set(n,{n,c:v.copy.get(n&65535)??n,at,...(M.filled?{filled:at.some(([a,b])=>{for(let i=a;i<=b;i++)if(FL.has(n*65536+i))return 1;return 0})}:{}),x:num(v,'x',n),y:num(v,'y',n)|0,score:(core(book(n))?1.6:1)*2.2*tf/(tf+1.2*(.25+.75*len/60)),copies:[]})}
  /* a page matched to a Sefaria passage (build/links.py). If it holds the passage, words standing in it count as a likely copy */
  if(M.links){const at=[...hits.values()],K=new Map(await Promise.all([...new Set(at.map(h=>Math.floor(h.n/M.links)))].map(async k=>[k,await file(`l/${k}.bin`,b=>JSON.parse(new TextDecoder().decode(b)))])));
   for(const h of at){const v=K.get(Math.floor(h.n/M.links))[h.n%M.links];if(!v)continue;let w=0,p=0,first=1/0,last=0,here=null,near=null;for(let i=1;i<v.length;i+=3){w+=v[i];p+=v[i+2];first=Math.min(first,p);last=Math.max(last,p);if(here===null&&h.at.some(([a,b])=>b>=w&&a<w+v[i+1]))here=p;if(near===null||w<=h.at[0][0])near=p;w+=v[i+1]}
    h.link={holds:v[0]===2,first,last,at:here??near,inside:here!==null};if(h.link.holds&&here!==null)h.x=here+1}}
  /* one result per passage: the Sefaria text if it matched, otherwise the first edition or scan that did */
  let folded=0;const lead=new Map();for(const n of hits.keys()){const c=bl.get(n>>>16).copy.get(n&65535);if(c===undefined)continue;const to=hits.has(c)?c:lead.get(c);if(to===undefined){lead.set(c,n);continue}hits.get(to).copies.push(n);hits.get(n).copyOf=to;folded++}
  return{hits:[...hits.values()],folded,words:w,forms:w.map(x=>TT.get(x).forms),by:Object.assign({},...[...TT.values()].map(t=>t.by)),ms:Date.now()-t0}}
 async function passage(n){const k=find(n,i=>T[i],T.length),r=(await file(`t/${k}.bin`,b=>JSON.parse(new TextDecoder().decode(b))))[n-T[k]];return{place:r[0],text:r[1],more:r.slice(2),book:book(n)}}
 const connections=async n=>num(await blocks(n>>>16),'conn',n)
 return{meta:M,book,search,passage,connections,stat}}

/* Every source at once. sources.json lists them: [{id,folder,name,credit,url,off}]. A source is taken away by deleting its row and folder.
   Results: {src,n,at,score,conn,link,copies:[{src,n,at,filled,link}]}. conn is null for a text that is not matched to a Sefaria passage.
   link {holds,first,last,at,inside}: a Geniza page likely holds, or quotes, Sefaria passages first to last; only one that holds it shares its connections.
   differs: the page holds a passage that Sefaria words differently at this spot, often a misreading, so it doesn't share the passage's connections.
   A copy of a Sefaria passage joins that passage's result, or stands for it when Sefaria's own wording differs. */
async function openAll(base,get){
 const one=p=>get?get(p):fetch(/^https:/.test(p)?p:base+p).then(async r=>{if(!r.ok)throw Error(r.status===404?'missing file':'network');return new Uint8Array(await r.arrayBuffer())});
 const L=JSON.parse(new TextDecoder().decode(await one('sources.json'))),E={},missing=[];
 /* a source that can't be reached is left out and named in missing, so the others still work */
 await Promise.all(L.map(async s=>{try{E[s.id]=await openSearch('',p=>one(s.folder+'/'+p))}catch(e){if(s.id==='sefaria')throw e;missing.push(s)}}));for(const s of missing)L.splice(L.indexOf(s),1);
 async function search(q,o={}){
  const t0=Date.now(),use=L.filter(s=>o.sources?o.sources.includes(s.id):!s.off),R=await Promise.all(use.map(s=>E[s.id].search(q,o))),out=[],G=new Map(),count={},by={};let filled=0,forms=[];for(const r of R)for(const w in r.by)by[w]=(by[w]||0)+r.by[w];
  const main=use.findIndex(s=>s.id==='sefaria');
  use.forEach((s,i)=>{const H=R[i].hits;count[s.id]=0;if(i===main)forms=R[i].forms;
   for(const h of H){if(h.filled&&!o.filled){filled++;continue}if(s.id!=='sefaria')count[s.id]++;else if(h.copyOf===undefined)count.sefaria++}});
  const say=(s,h)=>({src:s,n:h.n,at:h.at,...(h.filled?{filled:1}:{}),...(h.link?{link:h.link}:{})});
  if(main>=0)for(const h of R[main].hits)if(h.copyOf===undefined){const x={...say('sefaria',h),c:h.c,score:h.score,y:E.sefaria.book(h.n).y,copies:h.copies.map(n=>({src:'sefaria',n}))};G.set(h.c,x);out.push(x)}
  use.forEach((s,i)=>{if(i!==main)for(const h of R[i].hits){if(h.filled&&!o.filled)continue;const t=h.x&&(E[s.id].meta.to==='sefaria'||E[s.id].meta.links)&&E.sefaria?h.x-1:-1,g=t>=0&&G.get(t);
   if(g){g.copies.push(say(s.id,h));continue}
   const x={...say(s.id,h),score:h.score,y:h.y||E[s.id].book(h.n).y||null,copies:[]};if(t>=0){if((h.link||E[s.id].meta.scan)&&main>=0){x.differs=1;x.near=t}else{x.c=t;G.set(t,x)}}out.push(x)}});
  await Promise.all(out.map(async x=>{x.conn=x.c===undefined?null:await E.sefaria.connections(x.c)}));
  return{hits:out,count,by,filled,forms,ms:Date.now()-t0}}
 /* other forms of a word, commonest first (build/forms.py), for the option also:{word:[forms]} */
 const formFile=new Map();async function forms(w){if(!isHe(w))return plurals(w);const k=crc(w)%128;if(!formFile.has(k))formFile.set(k,one(`forms/${k}.bin`).then(gunzip).then(b=>JSON.parse(new TextDecoder().decode(b))).catch(e=>{formFile.delete(k);throw e}));const f=await formFile.get(k);return Object.hasOwn(f,w)?f[w]:[]}
 return{sources:L,missing,engines:E,search,forms,passage:(s,n)=>E[s].passage(n),stat:()=>Object.values(E).reduce((a,e)=>({bytes:a.bytes+e.stat.bytes,files:a.files+e.stat.files}),{bytes:0,files:0})}}
/* most connected first; texts with no connection data are spread evenly through the list, best match first among themselves */
function order(H,by){const best=(a,b)=>b.score-a.score||a.n-b.n;if(by==='best')return[...H].sort(best);if(by==='old')return[...H].sort((a,b)=>(a.y??9999)-(b.y??9999)||a.n-b.n);
 const A=H.filter(x=>x.conn!==null).sort((a,b)=>b.conn-a.conn||best(a,b)),B=H.filter(x=>x.conn===null).sort(best),out=[];let i=0,j=0;while(i<A.length||j<B.length)out.push(j>=B.length||i<A.length&&i*(B.length+1)<=(j+1)*A.length?A[i++]:B[j++]);return out}
/* split a passage into plain and marked parts; at = word ranges */
/* texts with editors' marks (meta.tokens) are split at spaces instead; a hole keeps its place, a line marker has none */
/* only Hebrew words are counted, except in the inscriptions (2), as in build/sources.py */
const tokens=(t,tok)=>[...t.matchAll(/\S+/g)].filter(m=>m[0][0]!=='/'&&(tok===2?/[\p{L}…◦]/u:/[א-ת…◦]/).test(m[0]));
function mark(text,at,tok,latin){const W=tok?tokens(text,tok):latin?[...text.matchAll(new RegExp(LATIN,'g'))]:[...text.matchAll(/[א-ת](?:[\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7"'״׳]*[א-ת])*/g)],out=[];let i=0;for(const[a,b]of[...at].sort((x,y)=>x[0]-y[0])){if(!W[a]||!W[b])continue;const s=W[a].index;let e=W[b].index+W[b][0].length;while(/[\u05b0-\u05c7]/.test(text[e]||''))e++;if(s<i)continue;out.push([text.slice(i,s),0],[text.slice(s,e),1]);i=e}out.push([text.slice(i),0]);return out}
const X={openSearch,openAll,order,mark,tokens,splitWords};if(typeof module!=='undefined'&&module.exports)module.exports=X;else Object.assign(root,X)
})(globalThis);
