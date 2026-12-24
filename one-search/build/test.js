// node test.js DATA : checks the engine against a plain read of every passage
const fs=require('fs/promises'),zlib=require('zlib'),path=require('path'),{openSearch}=require('../engine.js');const base=process.argv[2]||path.join(__dirname,'../data');
(async()=>{const E=await openSearch('',async p=>{try{return new Uint8Array(await fs.readFile(path.join(base,p)))}catch(e){throw Error(e.code==='ENOENT'?'missing file':e.message)}});
const PRE=['','ה','ו','ב','ל','מ','ש','כ','וה','וב','ול','ומ','וש','וכ','שה','שב','של','כש','מה','ומה','ושה','וכש','שמ','ד','וד','דה'];
const Q=['שעטנז','קול דממה דקה','פיקוח נפש','תיקון העולם','כבוד הבריות','ואהבת לרעך כמוך','יצר הרע','ביקור חולים','אב'],C=Q.map(()=>[0,0,0,0]),RX=/[א-ת](?:[\u05b0-\u05bd\u05bf\u05c1\u05c2\u05c7"'״׳]*[א-ת])*/g,V=Q.map(q=>q.split(' ').map(w=>new Set(PRE.map(p=>p+w))));
for(let k=0;k<E.meta.texts.length;k++)for(const[,t]of JSON.parse(zlib.gunzipSync(await fs.readFile(path.join(base,'t',k+'.bin'))))){const w=[...t.matchAll(RX)].map(m=>m[0].replace(/[^א-ת]/g,''));
 Q.forEach((q,i)=>{const s=q.split(' ');let a=0,b=0;for(let j=0;j+s.length<=w.length;j++){if(s.every((x,z)=>V[i][z].has(w[j+z])))a=1;if(s.every((x,z)=>x===w[j+z]))b=1}C[i][0]+=a;C[i][1]+=b;
 const P=V[i].map(v=>w.flatMap((x,j)=>v.has(x)?[j]:[]));if(P.every(p=>p.length)){C[i][2]++;const ev=P.flatMap((p,z)=>p.map(x=>[x,z])).sort((x,y)=>x[0]-y[0]);let near=0;for(let x=0;x<ev.length&&!near;x++){const g=new Set();for(let y=x;y<ev.length&&ev[y][0]-ev[x][0]<=10+s.length-1;y++){g.add(ev[y][1]);if(g.size===s.length)near=1}}C[i][3]+=near}})}
let bad=0;for(let i=0;i<Q.length;i++){const n=async o=>(await E.search(Q[i],o)).hits.length,got=[await n({}),await n({exact:1}),await n({mode:'all'}),await n({mode:'near'})],ok=got.join()===C[i].join();bad+=!ok;console.log(ok?'ok  ':'FAIL',Q[i],'phrase, exact, all, near:',got.join(' '),ok?'':'expected '+C[i])}
process.exit(bad?1:0)})()
