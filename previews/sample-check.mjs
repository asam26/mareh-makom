// Saves the finished check of the sample AI answer (CK_EX in index.html) to data/examples/ai-answer.json, which the page replays.
// Run it after changing the sample or how checking works: node previews/sample-check.mjs   (needs Playwright; asks Sefaria for the real results)
import {createRequire} from 'node:module';import fs from 'node:fs';import {fileURLToPath} from 'node:url';
const {chromium}=createRequire(import.meta.url)('playwright'),root=fileURLToPath(new URL('..',import.meta.url)),px=process.env.HTTPS_PROXY;
const b=await chromium.launch(px?{proxy:{server:px}}:{}),p=await (await b.newContext({ignoreHTTPSErrors:!!px})).newPage();
// the repository is served at the site's own address, with a way in to the page's functions
await p.route('https://marehmakom.org/**',r=>{let f=decodeURIComponent(new URL(r.request().url()).pathname);if(f.endsWith('/'))f+='index.html';f=root+f.slice(1);if(!fs.existsSync(f)||f.endsWith('ai-answer.json'))return r.fulfill({status:404,body:''});
 if(f===root+'index.html'){let d=fs.readFileSync(f,'utf8');const i=d.lastIndexOf('}',d.lastIndexOf('</script>'));return r.fulfill({contentType:'text/html;charset=utf-8',body:d.slice(0,i)+'\n;window.__e=s=>eval(s);\n'+d.slice(i)})}return r.fulfill({path:f})});
await p.goto('https://marehmakom.org/');await p.evaluate(()=>{__e('ckRun(CK_EX)')});
await p.waitForFunction(()=>__e('CK.done'),null,{timeout:150000});
const X=await p.evaluate(()=>__e(`(()=>{const x=o=>o&&{ref:o.ref,he:o.he,path:o.path,heb:o.heb,date:o.date,v:{versionTitle:o.v.versionTitle,language:o.v.language,languageFamilyName:o.v.languageFamilyName},src:o.src,n:o.n,url:o.url,name:o.name,sub:o.sub,credit:o.credit,j:{...o.j,got:[...o.j.got],parts:o.j.parts.map(({W,...p})=>p)}};
return JSON.parse(JSON.stringify({raw:CK_EX,at:CK.at,C:CK.C.map(({d,...c})=>c),Q:CK.Q.map(({near,...q})=>({...q,cite:CK.C.indexOf(q.cite),hit:x(q.hit),seen:x(q.seen),close:x(q.close)}))}))})()`));
await b.close();const st=X.Q.map(q=>q.st).join(' ');console.log(st);
if(st!=='chg ok chg else none')throw new Error('The sample no longer gives the five results it is meant to show, so nothing was saved');
fs.writeFileSync(root+'data/examples/ai-answer.json',JSON.stringify(X)+'\n');
