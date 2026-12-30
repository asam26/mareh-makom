/* Mareh Makom for AI assistants: a small MCP server (Streamable HTTP, no sessions, nothing stored).
   Cloudflare's free plan allows about 10 ms of computing per question, so heavy tables are read at startup,
   translations are worked out ahead by build.mjs, and tracing checks only the likeliest passages. */
import { ED, HEB, UNS, QT_MAX, QT_EQ, QT_LV, qtPlain, qtWords, qtWeigh, qtPlan, qtJudge, qtSame, validYear, centKey, centLabel, ERAS, eraIdx, swTotal, onceOf, GN_PX } from './gen/site.js';
import { CENTS, EDITIONS, COMMON } from './gen/data.js';
import { shard, skel } from './spell.js';
import { geniza, scrolls, tanakh } from './sources.js';
import { SITE, Told, clean, sefaria } from './util.js';

const SEARCH = 'https://www.sefaria.org/api/search-wrapper';
const RT_TMIN = 50000, TRACE_Q = 4, TRACE_SIZE = 25, TRACE_CHECK = 10;
{ const c = new Map(), p = new Map(), L = new Set(); for (const [code, path, yr, he, en] of EDITIONS) { const x = { path, yr, r: [he, en] }; c.set(code, x); p.set(path, x); L.add(code.length) } ED.d = { c, p, L: [...L].sort((a, b) => b - a) } }
const FREQ = new Map(); for (const l of ['he', 'en']) for (const [k, v] of Object.entries(COMMON[l])) for (const w of v.split(' ')) FREQ.set(w, 2 ** (k / 3));

async function search(b, read = r => r.json()) {
  for (let i = 0; ; i++) {
    let r; try { r = await fetch(SEARCH, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type: 'text', start: 0, filters: [], filter_fields: [], ...b }), signal: AbortSignal.timeout(20000) }) }
    catch (e) { throw new Told('Sefaria did not answer in time. Please try again in a minute.') }
    if (r.ok) return read(r);
    await r.body?.cancel();
    if (i || (r.status !== 429 && r.status < 500)) throw new Told(r.status === 429 ? 'Sefaria is getting too many requests right now. Please try again in a minute.' : `Sefaria couldn’t answer this search (error ${r.status}).`);
    await new Promise(ok => setTimeout(ok, 1500));
  }
}
/* the count by passage comes as up to 10,000 groups (800 KB), biggest first. Reading them all would use most of the time allowed,
   so everything after the first group of one is cut before reading and worked out from the totals: onceOf() needs only how many there are */
async function readOnce(r) {
  let t = await r.text(); const o = t.search(/"order":\s*\{/), b = o < 0 ? -1 : t.indexOf('"buckets"', o), one = /"doc_count":\s*1\s*\}/g; if (b < 0) return JSON.parse(t);
  one.lastIndex = b; const m = one.exec(t), end = m && t.indexOf(']', m.index); if (!m || end < 0) return JSON.parse(t);
  const d = JSON.parse(t.slice(0, m.index + m[0].length) + t.slice(end)), a = d.aggregations, all = a.path.buckets.reduce((n, x) => n + x.doc_count, 0);
  a.order.sum_other_doc_count = Math.max(0, all - a.order.buckets.reduce((n, x) => n + x.doc_count, 0)); return d;
}
const SRC = ['ref', 'path', 'comp_date', 'version', 'lang'], snip = (h, n = 220) => { const t = qtPlain((Object.values(h.highlight || {})[0] || [])[0]).replace(/\s+/g, ' ').trim(); return t.length > n ? t.slice(0, n) + '…' : t };
const year = d => validYear(Array.isArray(d) ? d[0] : d), yr = y => y == null ? 'undated' : y < 0 ? -y + ' BCE' : y + ' CE';
/* Sefaria's dates are kept, and books scholars date quite differently carry a warning */
const unsure = path => { const t = String(path || '').split('/').pop(); return Object.hasOwn(UNS, t) ? { date_warning: `Uncertain. Scholars usually say ${UNS[t][1]}.` } : {} };

async function wordOverTime({ word }) {
  const q = clean(word, 120).replace(/[\u0591-\u05c7]/g, '').replace(/["“”„]/g, ''), he = HEB.test(q);
  const b = { query: q, field: he ? 'naive_lemmatizer' : 'exact', slop: 10, sort_method: 'sort', sort_fields: ['comp_date', 'order'], sort_reverse: false, source_proj: SRC };
  /* the earliest passages are looked up as typed, or look-alikes that Hebrew matching lets in would come first */
  const [d, early] = await Promise.all([search({ ...b, size: 0, aggs: ['path', 'comp_date', 'order'] }, readOnce), search({ ...b, field: 'exact', size: 25 }).catch(() => null)]);
  const O = onceOf(d, he), link = `${SITE}#${new URLSearchParams({ q, view: 'visual' })}`;
  if (!swTotal(d)) return { word: q, passages: 0, note: 'No passages found in Sefaria’s library. Try another spelling, or the Hebrew.', full_charts: link };
  const paths = O ? O.path : d.aggregations.path.buckets, years = O ? O.years : d.aggregations.comp_date.buckets, C = new Map(), E = new Map(), K = new Map(); let dated = 0;
  for (const b of years) { const y = validYear(b.key); if (y == null) continue; dated += b.doc_count; const c = centKey(y), e = eraIdx(y); C.set(c, (C.get(c) || 0) + b.doc_count); E.set(e, (E.get(e) || 0) + b.doc_count) }
  for (const b of paths) { const k = b.key.split('/')[0]; K.set(k, (K.get(k) || 0) + b.doc_count) }
  const total = O ? O.n : swTotal(d), seen = new Set(), first = [];
  for (const h of early ? early.hits.hits : []) { const s = h._source; if (year(s.comp_date) == null || seen.has(s.ref)) continue; seen.add(s.ref); first.push({ ref: s.ref, date: yr(year(s.comp_date)), ...unsure(s.path), excerpt: snip(h), link: sefaria(s.ref) }); if (first.length === 5) break }
  return { word: q, passages: total, ...(O && !O.est ? {} : { count_is_estimate: true }), dated_passages: dated,
    by_century: [...C].sort((a, b) => a[0] - b[0]).map(([c, n]) => { const w = (CENTS[c] || [])[he ? 0 : 1] || 0; return { century: centLabel(c), passages: n, per_100k_words: w >= RT_TMIN ? +(n / w * 1e5).toFixed(1) : null } }),
    by_era: [...E].sort((a, b) => a[0] - b[0]).map(([e, n]) => ({ era: ERAS[e].n, years: ERAS[e].r, passages: n })),
    top_corpora: [...K].sort((a, b) => b[1] - a[1]).slice(0, 7).map(([corpus, passages]) => ({ corpus, passages })),
    top_books: paths.slice(0, 7).map(b => ({ book: b.key.split('/').pop(), corpus: b.key.split('/')[0], passages: b.doc_count })),
    earliest_spelled_as_typed: first,
    ...(() => { const L = paths.filter(b => Object.hasOwn(UNS, b.key.split('/').pop())).map(b => { const t = b.key.split('/').pop(); return { book: t, passages: b.doc_count, dated_here: yr(UNS[t][0]), scholars_usually_say: UNS[t][1] } }); return L.length ? { books_with_uncertain_dates: L } : {} })(),
    how_to_read: `Each passage counts once, however many editions Sefaria has. ${he ? 'Hebrew matching ignores vowels and prefixes and allows spelling variants, so some look-alikes are included: a handful of matches in early centuries may be other words. Trust earliest_spelled_as_typed for when this exact spelling first appears; forms with a prefix or ending can be earlier.' : 'English matches the word exactly, in translations and English works.'} Passages are dated by when Sefaria says their book was composed, not by the passage. Where books_with_uncertain_dates or a date_warning appears, tell the person: those books shift the early and medieval counts. per_100k_words corrects for how much writing survives from each century; it is null where too little survives to compare.`,
    full_charts: link };
}

/* the passages behind a number from word_over_time. Sefaria counts them by year and can list chosen years, oldest first.
   It stops at 10,000 results, so the far half of a very long list is read from the other end */
const LIST = 40, RAW = 100, MAXR = 10000;
const century = (a, b) => { const k = a == null || b == null ? null : centKey(a); return k != null && centKey(b) === k && b - a === 99 ? k : null };
function around(h, n = 90) {
  const t = (Object.values(h.highlight || {})[0] || []).find(x => x.includes('<b>')) || '', i = t.indexOf('<b>'); if (i < 0) return { excerpt: snip(h), words: [] };
  const words = [...new Set([...t.matchAll(/<b>(.*?)<\/b>/g)].map(x => qtPlain(x[1]).replace(/[\u0591-\u05c7]/g, '')))], j = t.indexOf('</b>', i), one = x => qtPlain(x).replace(/\s+/g, ' ');
  let a = one(t.slice(0, i)), b = one(t.slice(j + 4)); if (a.length > n) a = '…' + a.slice(-n).replace(/^\S*\s/, ''); if (b.length > n) b = b.slice(0, n).replace(/\s\S*$/, '') + '…';
  return { excerpt: (a + '**' + one(t.slice(i + 3, j)) + '**' + b).trim(), words };
}
async function listPassages({ word, from_year, to_year, within, start }) {
  const q = clean(word, 120).replace(/[\u0591-\u05c7]/g, '').replace(/["“”„]/g, ''), he = HEB.test(q), num = (v, d) => { if (v == null || v === '') return d; if (!Number.isInteger(+v)) throw new Told('Give years as whole numbers, with a minus sign for BCE, such as 1201 or -200.'); return +v };
  const lo = num(from_year, null), hi = num(to_year, null), from = Math.max(0, num(start, 0)); if (lo != null && hi != null && lo > hi) throw new Told('from_year has to come before to_year. BCE years take a minus sign.');
  const b = { query: q, field: he ? 'naive_lemmatizer' : 'exact', slop: 10, sort_method: 'sort', sort_fields: ['comp_date', 'order'], sort_reverse: false, source_proj: SRC };
  let path = null; const link = new URLSearchParams({ q });
  if (within) {
    const want = clean(within, 120).toLowerCase(), d = await search({ ...b, size: 0, aggs: ['path'] }), P = d.aggregations?.path?.buckets || [], ends = new Set();
    /* a corpus or a book, by the name word_over_time gives it. The shortest path with that name is the widest */
    for (const x of P) { const s = x.key.split('/'); s.forEach((n, i) => { if (n.toLowerCase() === want) ends.add(s.slice(0, i + 1).join('/')) }) }
    path = [...ends].sort((x, y) => x.split('/').length - y.split('/').length || x.length - y.length)[0];
    if (!path) { const near = [...new Set(P.map(x => x.key.split('/').pop()).filter(n => n.toLowerCase().includes(want)))].slice(0, 7), tops = [...new Set(P.map(x => x.key.split('/')[0]))]; throw new Told(`No passages with this word in “${within}”. ${near.length ? 'Did you mean: ' + near.join('; ') + '?' : 'Corpora that have it: ' + tops.join(', ') + '.'}`) }
    b.filters = [path]; b.filter_fields = ['path']; link.set('in', path);
  }
  const c = century(lo, hi); if (c != null) link.set('c', c); const full_list = SITE + '#' + link;
  /* the first batch also gets the total, counted as word_over_time counts it. Later batches only need the years */
  const d = await (from ? search({ ...b, size: 0, aggs: ['comp_date'] }) : search({ ...b, size: 0, aggs: ['path', 'comp_date', 'order'] }, readOnce)), Y = (d.aggregations?.comp_date?.buckets || []), O = Y.length && !from ? onceOf(d, he) : null;
  const inR = k => { const y = validYear(k); return y != null && (lo == null || y >= lo) && (hi == null || y <= hi) }, hit = Y.filter(x => inR(x.key)), add = L => L.reduce((n, x) => n + x.doc_count, 0), all = add(Y);
  const asked = { word: q, ...(path ? { within: path.split('/').join(' > ') } : {}), years: lo == null && hi == null ? 'all dated passages' : `${lo == null ? 'the beginning' : yr(lo)} to ${hi == null ? 'today' : yr(hi)}` };
  if (!hit.length) return { ...asked, passages: 0, note: 'No dated passages here.' + (all ? ' There are some in other years: word_over_time shows where.' : ''), full_list };
  const total = O ? add(O.years.filter(x => inR(x.key))) : add(hit), N = add(hit), size = Math.min(RAW, N - from);
  if (size <= 0) throw new Told('That is past the end of the list.');
  /* only the years this batch falls in are asked for, so a list of any length can be read to its end */
  let at = from, ask = []; for (const x of hit.sort((x, y) => x.key - y.key)) { if (!ask.length && at >= x.doc_count) { at -= x.doc_count; continue } ask.push(x); if (add(ask) >= at + size) break }
  const n = add(ask), back = at + size > MAXR; if (back) at = n - at - size;
  if (at + size > MAXR) return { ...asked, note: 'Sefaria can’t list this far into so common a word. Ask for one corpus or book with “within”.', full_list };
  const r = await search({ ...b, start: at, size, sort_reverse: back, filters: [...(b.filters || []), ...ask.map(x => x.key)], filter_fields: [...(b.filter_fields || []), ...ask.map(() => 'comp_date')] }), H = r.hits.hits; if (back) H.reverse();
  /* editions of a passage come one after another. The last passage may go on past this batch, so it is left for the next one */
  const G = []; for (const h of H) { const g = G[G.length - 1]; if (g && g[0]._source.ref === h._source.ref) g.push(h); else G.push([h]) }
  if (from + size < N && G.length > 1) G.pop(); const show = G.slice(0, LIST), used = show.reduce((n, g) => n + g.length, 0), next = from + used, bare = q.split(' ').length === 1 ? q : null, books = new Map();
  const rows = show.map(g => { const x = g.map(h => around(h)), o = x.find(e => bare && e.words.includes(bare)) || x[0], m = g[0]._source, w = he && bare && !o.words.some(v => v === bare || v.endsWith(bare) && GN_PX.includes(v.slice(0, -bare.length))) ? o.words[0] : null, u = unsure(m.path), t = m.path.split('/').pop(); if (u.date_warning) books.set(t, u.date_warning);
    return { ref: m.ref, date: yr(year(m.comp_date)), corpus: m.path.split('/')[0], ...(w ? { matched_instead: w } : {}), excerpt: o.excerpt, link: sefaria(m.ref) } });
  const whole = !from && next >= N;
  return { ...asked, ...(from ? {} : { passages: whole ? rows.length : total, ...(whole || O && !O.est ? {} : { count_is_estimate: true }) }), listed_here: rows.length, passages_listed: rows,
    ...(next < N ? { more: `There are more. Ask again with start: ${next}.`, next_start: next } : { end_of_list: true }),
    ...(books.size ? { books_with_uncertain_dates: Object.fromEntries(books) } : {}),
    how_to_read: `Oldest first, each passage once however many editions Sefaria has. Dates are when Sefaria says the book was composed; pass on books_with_uncertain_dates. **Stars** mark the word.${he ? ' Hebrew matching ignores vowels and prefixes and lets in look-alikes: where matched_instead appears, the passage has that form, which may be a related form or a different word. Say so rather than counting it as certain.' : ''} Passages in works with no date are not listed.`, full_list };
}

const VERS = { jps17: 'JPS 1917', jps85: 'JPS 1985', jps23: 'JPS gender-sensitive (2023)', koren: 'Koren Jerusalem Bible', metsudah: 'Metsudah (Torah and some other books)', silver: 'Silverstein, following Rashi (Torah and Writings)', cjps: 'The Contemporary Torah, JPS 2006 (Torah)', kulp: 'Mishnah Yomit, Joshua Kulp', davidson: 'William Davidson Edition, Steinsaltz', commun: 'Sefaria community translation', silverm: 'Silverstein, following Bartenura', eight: 'Eighteen Treatises', open: 'Open Mishnah' };
async function translators({ word }, env) {
  const w = clean(word, 60).replace(/[\u0591-\u05c7]/g, ''), link = `${SITE}#${new URLSearchParams({ q: w, view: 'visual' })}`;
  if (!/^[א-ת]{2,}$/.test(w)) throw new Told('Give one Hebrew word in Hebrew letters, such as חסד.');
  const get = async p => { const r = await env.ASSETS.fetch('https://assets.local/' + p); if (r.ok) return r.json(); await r.body?.cancel(); return null };
  let hit = (await get(`s/${shard(w)}.json`) || {})[w], as = w;
  if (!hit && w.length > 3) { const k = '~' + skel(w); as = (await get(`s/${shard(k)}.json`) || {})[k]; if (as) hit = (await get(`s/${shard(as)}.json`) || {})[as] }
  if (!hit) return { word: w, found: false, note: 'This word is not in the Hebrew Bible or the Mishnah in this spelling. Only those two are covered.', full_charts: link };
  const D = await get(`r/${hit[0][0]}.json`), part = X => X && { times: X.n, translations: X.rows.map(r => ({ translation: VERS[r.v] || r.v, places: r.n, renderings: r.top.map(([t, c]) => ({ english: t, times: c, percent: +(c / r.n * 100).toFixed(1) })), different_words: r.k, no_single_word: r.no })), where_they_differ_most: X.diff.map(([ref, o]) => ({ ref, link: sefaria(ref), words: Object.fromEntries(Object.entries(o).map(([v, t]) => [VERS[v] || v, t || '(no single word)'])) })) };
  return { word: w, ...(as !== w ? { matched_spelling: as } : {}), dictionary_form: D.h, bible: part(D.b), mishnah: part(D.m),
    ...(hit.length > 1 ? { could_also_be: hit.slice(1).map(x => ({ dictionary_form: x[2], english: x[3], times_with_this_spelling: x[1] })) } : {}),
    how_to_read: 'Software matched each Hebrew word to its English; in a spot check about 9 in 10 matches were right. Every form of the word counts, with prefixes and endings. Percentages are of the places each translation covers. Covers the Hebrew Bible and the Mishnah only. Hebrew word forms: Open Scriptures Hebrew Bible (CC BY 4.0).',
    full_charts: link };
}

async function tracePassage({ passage }) {
  const text = qtPlain(clean(passage, 1500)), all = qtWords(text); if (all.length < 3) throw new Told('Give at least three words of the passage.');
  const P = all.slice(0, QT_MAX), heb = P.filter(p => HEB.test(p.n)).length * 2 > P.length; qtWeigh(P, FREQ); QT_EQ.clear();
  const plan = qtPlan(P), n = Math.min(plan.length, TRACE_Q), picks = Array.from({ length: n }, (_, i) => plan[n > 1 ? Math.round(i * (plan.length - 1) / (n - 1)) : 0]);
  /* a much-quoted line fills the best-known results with editions and commentaries, so the likeliest search is also sent oldest first, which brings up where it comes from */
  const sends = picks.map(x => [x, { sort_method: 'score', sort_fields: ['pagesheetrank'], sort_score_missing: 0.04 }]); sends.push([picks[n >> 1], { sort_method: 'sort', sort_fields: ['comp_date', 'order'], sort_reverse: false }]);
  let failed = 0, err; const by = new Map(), wt = new Map();
  /* a shared word counts for the word of the passage it matches, once, so a verse isn't outranked by rarer forms of the same words */
  const like = w => { let v = wt.get(w); if (v === undefined) { v = -1; let b = .74; const x = (qtWords(w)[0] || {}).n; if (x) P.forEach((p, i) => { const q = qtSame(p.n, x); if (q > b) { b = q; v = i } }); wt.set(w, v) } return v };
  const docs = await Promise.all(sends.map(([x, sort]) => search({ query: x.q, field: heb ? 'naive_lemmatizer' : 'exact', slop: x.slop, size: n < 3 ? TRACE_SIZE * 2 : TRACE_SIZE, source_proj: SRC, ...sort }).catch(e => { failed++; err = e; return null })));
  if (failed === sends.length) throw err;
  for (const d of docs) for (const h of d ? d.hits.hits : []) {
    const s = h._source; let m = by.get(s.ref); if (!m) by.set(s.ref, m = { ref: s.ref, y: year(s.comp_date), path: s.path, corpus: String(s.path).split('/')[0], w: new Set(), t: '', n: 0 });
    for (const t of Object.values(h.highlight || {})[0] || []) { let k = 0; for (const x of t.matchAll(/<b>(.*?)<\/b>/g)) { m.w.add(x[1]); k++ } if (k > m.n) { m.n = k; m.t = t } }
  }
  const cand = [...by.values()]; for (const m of cand) { m.s = 0; const got = new Set(); for (const w of m.w) got.add(like(w)); got.delete(-1); for (const i of got) m.s += P[i].w }
  const rows = [];
  /* likeliest first, then oldest; one place from each chapter or page before a second from the same one */
  cand.sort((a, b) => b.s - a.s || (a.y ?? 1e9) - (b.y ?? 1e9)); const secs = new Set(), again = [], check = cand.filter(m => { const k = m.ref.replace(/[ :]\d+$/, ''); if (secs.has(k)) { again.push(m); return false } secs.add(k); return true }).concat(again).slice(0, TRACE_CHECK);
  for (const m of check) {
    /* only the stretch around the shared words is compared, which keeps the work small */
    const i = m.t.indexOf('<b>'), j = m.t.lastIndexOf('</b>'), from = i > 80 ? m.t.indexOf(' ', i - 80) + 1 : 0, to = j + 84 < m.t.length ? m.t.lastIndexOf(' ', j + 84) : m.t.length, t = qtPlain(m.t.slice(Math.min(from, i), Math.max(to, j + 4))).slice(0, 500), r = qtJudge(P, [t]);
    if (r.ok) rows.push({ ref: m.ref, date: yr(m.y), ...unsure(m.path), corpus: m.corpus, match: QT_LV[r.lv], shared: Math.round(r.cov * 100) + '%', excerpt: t.replace(/\s+/g, ' '), link: sefaria(m.ref), y: m.y ?? 1e9 });
  }
  rows.sort((a, b) => a.y - b.y); for (const r of rows) delete r.y;
  return { passage: P.map(p => p.t).join(' '), ...(all.length > QT_MAX ? { cut_to: `the first ${QT_MAX} words` } : {}), ...(failed ? { incomplete: `${failed} of ${sends.length} searches failed, so some places are missing` } : {}),
    found: rows.length, places: rows,
    how_to_read: 'A quick look, oldest first: only the likeliest passages were compared, so there are usually more. The link runs the full trace, which checks many more. Dates are when Sefaria says each book was composed; pass on any date_warning. "shared" is how much of your passage was found there, with rare words counting more.',
    full_trace: SITE + '#trace=' + encodeURIComponent(text) };
}

const RO = { readOnlyHint: true, openWorldHint: true }, str = (k, d) => ({ type: 'object', properties: { [k]: { type: 'string', description: d } }, required: [k] });
const START = { type: 'integer', description: 'Leave out at first. To see more of the list, give the next_start from the last answer.' };
const TOOLS = [
  { run: wordOverTime, name: 'word_over_time', title: 'A word over the centuries', annotations: RO, description: 'How the use of a word or phrase changes over the centuries in Jewish texts: how many passages in Sefaria’s library have it in each century and era, corrected for how much writing survives, plus the corpora and books that use it most and its earliest passages. Hebrew, Aramaic or English. Always give the person the full_charts link.', inputSchema: str('word', 'A word or short phrase, such as שכינה or "repentance". Hebrew finds far more than English.') },
  { run: listPassages, name: 'list_passages', title: 'The passages behind a number', annotations: RO, description: 'Lists the actual passages behind a count from word_over_time, oldest first, so a claim can be checked: for example every 13th-century passage with שכינה, or the Talmud passages with תשובה. Gives each reference, date, excerpt and link, 40 at a time. Always give the person the full_list link.', inputSchema: { type: 'object', properties: { word: { type: 'string', description: 'The word or short phrase, spelled as for word_over_time.' }, from_year: { type: 'integer', description: 'First year, minus for BCE. The 13th century CE is 1201 to 1300; the 2nd century BCE is -200 to -101.' }, to_year: { type: 'integer', description: 'Last year, minus for BCE.' }, within: { type: 'string', description: 'Only this corpus or book, named as in word_over_time, such as Kabbalah or Zohar.' }, start: START }, required: ['word'] } },
  { run: translators, name: 'how_translators_render', title: 'How translators render a word', annotations: RO, description: 'How English translations of the Hebrew Bible and the Mishnah render one Hebrew word: the English words each translation chooses and how often, and the verses where translators differ most. Always give the person the full_charts link.', inputSchema: str('word', 'One Hebrew word in Hebrew letters, such as חסד. The dictionary form works best.') },
  { run: tracePassage, name: 'trace_passage', title: 'Where a passage reappears', annotations: RO, description: 'Where a quotation reappears across Jewish texts, oldest first, even when the wording differs a little. Returns the closest matches it can check quickly, not all of them. Hebrew or Aramaic works far better than English. Always give the person the full_trace link, which runs the complete trace.', inputSchema: str('passage', `The quotation, 3 to ${QT_MAX} words, in its original language.`) },
  { run: tanakh, name: 'every_form_in_tanakh', title: 'Every form of a word in Tanakh', annotations: RO, description: 'Every verse of the Hebrew Bible that has a word in any of its forms (חסד also finds חסדו and חסדיך but not חסיד), from hand-checked word data rather than spelling. Gives exact verse counts, the written forms, counts by book and the verses, 25 at a time. More complete and accurate than word_over_time for the Bible. Always give the person the full_charts link.', inputSchema: { type: 'object', properties: { word: { type: 'string', description: 'One Hebrew word in Hebrew letters, in any form.' }, dictionary_word: { type: 'string', description: 'Only when a spelling can be more than one word: the id of the one meant, from could_also_be.' }, book: { type: 'string', description: 'Only this book of Tanakh, such as Psalms.' }, start: START }, required: ['word'] } },
  { run: scrolls, name: 'search_dead_sea_scrolls', title: 'The Dead Sea Scrolls', annotations: RO, description: 'Lines of the Dead Sea Scrolls that have a Hebrew or Aramaic word, with the scroll, column and line. Marks which words survive and which modern editors filled in, and keeps copies of biblical books apart from other writings. Always give the person the site link.', inputSchema: { type: 'object', properties: { word: { type: 'string', description: 'One word in Hebrew letters.' }, kind: { type: 'string', enum: ['all', 'other writings', 'bible copies'], description: 'Which scrolls to list. All by default.' }, include_filled_in: { type: 'boolean', description: 'Also list lines where the word itself is lost and was filled in by editors. No by default.' }, start: START }, required: ['word'] } },
  { run: geniza, name: 'search_cairo_geniza', title: 'The Cairo Geniza', annotations: RO, description: 'Documents from the Cairo Geniza that have a word: letters, contracts and lists transcribed or described by scholars (Princeton Geniza Project), with date, shelfmark, excerpt and link, plus counts and examples from manuscripts read by a computer (MiDRASH). Always give the person the site link.', inputSchema: { type: 'object', properties: { word: { type: 'string', description: 'One word. Hebrew letters search the transcriptions (Hebrew, Aramaic, Judaeo-Arabic); English searches descriptions and translations.' }, start: START }, required: ['word'] } }];

const VERSIONS = ['2025-11-25', '2025-06-18', '2025-03-26'];
async function answer(m, env) {
  const ok = result => ({ jsonrpc: '2.0', id: m.id, result }), bad = (code, message) => ({ jsonrpc: '2.0', id: m.id ?? null, error: { code, message } });
  if (m.method === 'initialize') { const v = m.params?.protocolVersion; return ok({ protocolVersion: VERSIONS.includes(v) ? v : VERSIONS[0], capabilities: { tools: {} }, serverInfo: { name: 'mareh-makom', title: 'Mareh Makom', version: '0.2.0', websiteUrl: SITE }, instructions: 'Mareh Makom traces words and passages through Jewish textual history, using Sefaria’s public API. It is an independent project, not run by Sefaria. To read or quote full texts, use Sefaria’s own MCP. Share the marehmakom.org link in each answer.' }) }
  if (m.method === 'ping') return ok({});
  if (m.method === 'tools/list') return ok({ tools: TOOLS.map(({ run, ...t }) => t) });
  if (m.method === 'tools/call') {
    const t = TOOLS.find(t => t.name === m.params?.name); if (!t) return bad(-32602, 'Unknown tool');
    try { return ok({ content: [{ type: 'text', text: JSON.stringify(await t.run(m.params.arguments || {}, env)) }] }) }
    catch (e) { if (!(e instanceof Told)) console.error(e); return ok({ isError: true, content: [{ type: 'text', text: e instanceof Told ? e.message : 'Something went wrong. Please try again.' }] }) }
  }
  return bad(-32601, 'Method not found');
}
const CORS = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type, Accept, Authorization, Mcp-Protocol-Version, Mcp-Session-Id' };
export default {
  async fetch(req, env) {
    if (new URL(req.url).pathname !== '/mcp') return new Response('Mareh Makom for AI assistants. Connect to /mcp. The site is ' + SITE + '\n', { status: new URL(req.url).pathname === '/' ? 200 : 404 });
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });
    if (req.method !== 'POST') return new Response(null, { status: 405, headers: { ...CORS, Allow: 'POST, OPTIONS' } });
    if (+req.headers.get('content-length') > 20000) return Response.json({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Too long' } }, { status: 413, headers: CORS });
    let m; try { m = await req.json() } catch (e) { return Response.json({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Not valid JSON' } }, { status: 400, headers: CORS }) }
    if (!m || Array.isArray(m) || typeof m.method !== 'string') return m && !Array.isArray(m) && ('result' in m || 'error' in m) ? new Response(null, { status: 202, headers: CORS }) : Response.json({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Send one request at a time' } }, { status: 400, headers: CORS });
    if (m.id === undefined) return new Response(null, { status: 202, headers: CORS });
    return Response.json(await answer(m, env), { headers: CORS });
  }
};
