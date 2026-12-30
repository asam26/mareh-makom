/* Runs the Worker in Cloudflare's own runtime (workerd, through miniflare) and calls it with the official MCP client.
   Computing time is read from the workerd process, once for a fresh start and then warm. Sefaria's answers are real, saved in test/cache on first use.
   Needs: npm i --no-save miniflare@4 @modelcontextprotocol/sdk esbuild */
import fs from 'node:fs'; import crypto from 'node:crypto'; import { execSync } from 'node:child_process';
import { Miniflare, Response } from 'miniflare'; import { build } from 'esbuild';
import { Client } from '@modelcontextprotocol/sdk/client/index.js'; import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';
const here = new URL('../', import.meta.url).pathname, cache = here + 'test/cache/'; fs.mkdirSync(cache, { recursive: true });
const js = (await build({ entryPoints: [here + 'src/worker.js'], bundle: true, format: 'esm', write: false, minify: true, charset: 'utf8' })).outputFiles[0].text; console.log('worker', Math.round(js.length / 1024) + ' KB');
let calls = 0, live = 0, slot = Promise.resolve();
const out = async req => { calls++; const get = req.method === 'GET', body = get ? req.url : await req.text(), f = cache + crypto.createHash('md5').update(body).digest('hex') + '.json'; if (fs.existsSync(f)) return new Response(fs.readFileSync(f)); live++; const go = slot; slot = go.then(() => new Promise(r => setTimeout(r, 1200))); await go; const r = await fetch(req.url, get ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body }), t = await r.text(); if (r.ok) fs.writeFileSync(f, t); return new Response(t, { status: r.status }) };
const cpu = pid => fs.readdirSync(`/proc/${pid}/task`).reduce((a, t) => a + +fs.readFileSync(`/proc/${pid}/task/${t}/schedstat`, 'utf8').split(' ')[0], 0) / 1e6;
const start = async () => { const before = new Set(pids()); const mf = new Miniflare({ modules: [{ type: 'ESModule', path: 'worker.js', contents: js }], compatibilityDate: '2025-12-01', outboundService: out, assets: { directory: here + 'public', binding: 'ASSETS', routerConfig: { invoke_user_worker_ahead_of_assets: true, has_user_worker: true } } }); const url = await mf.ready; return { mf, url, pid: pids().find(p => !before.has(p)) } };
const pids = () => { try { return execSync('pgrep -x workerd').toString().trim().split('\n') } catch (e) { return [] } };
const connect = async url => { const c = new Client({ name: 'test', version: '1' }); await c.connect(new StreamableHTTPClientTransport(new URL('/mcp', url))); return c };
let base = 0; const CASES = JSON.parse(fs.readFileSync(here + 'test/cases.json')), show = process.argv.includes('--show');
const only = (process.argv.find(a => a.startsWith('--only=')) || '').slice(7);
for (const [name, args] of CASES.filter(c => !only || only.split(',').includes(c[0]))) {
  const { mf, url, pid } = await start(), c = await connect(url); if (name === CASES[0][0] && args === CASES[0][1]) console.log('tools', (await c.listTools()).tools.map(t => t.name).join(', '));
  { const a = cpu(pid); for (let i = 0; i < 5; i++) await c.ping(); await new Promise(o => setTimeout(o, 60)); base = (cpu(pid) - a) / 5 }
  const t = []; let r, n; for (let i = 0; i < 8; i++) { calls = 0; const a = cpu(pid); r = await c.callTool({ name, arguments: args }); await new Promise(o => setTimeout(o, 60)); t.push(cpu(pid) - a); n = calls }
  const text = r.content[0].text, w = t.slice(3).sort((a, b) => a - b); console.log(`${name} ${JSON.stringify(Object.values(args)[0]).slice(0, 40)} | first ${t[0].toFixed(1)} ms, warm ${w[2].toFixed(1)} ms | an empty request ${base.toFixed(1)} ms | ${n} searches | ${text.length} chars${r.isError ? ' | ERROR ' + text : ''}`);
  if (show) console.log(text, '\n'); await c.close(); await mf.dispose();
}
console.log('live searches', live);
