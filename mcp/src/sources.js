/* The site's own sources, looked up in ready-made files: the Cairo Geniza, the Dead Sea Scrolls, and every word of Tanakh by its dictionary form.
   Nothing here asks Sefaria. The files and their formats are the site's (see ../data), read the way its own code reads them. */
import { OWN } from './gen/data.js';
import { gnFold, gnLine, gnForms, gnFind, gnShort, gnDate, byFile, dsPlain, dsWhere } from './gen/site.js';
import { SITE, Told, clean, sefaria, asset, startAt, page } from './util.js';

const site = (q, o) => `${SITE}#${new URLSearchParams({ q, ...o })}`;
const hebrew = (word, eg) => { const w = clean(word, 60).normalize('NFC').replace(/[\u0591-\u05bd\u05bf-\u05c7"”“״׳’‘']/g, ''); if (!/^[א-ת]{2,}$/.test(w)) throw new Told(`Give one word in Hebrew letters, such as ${eg}. Phrases can’t be searched here.`); return w };
const spread = async (keys, get) => new Map(await Promise.all([...new Set(keys)].map(async k => [k, await get(k)])));
/* gnFind reads a text word by word, which is slow for a long one, so it is first tried on the stretch around each place that has the letters */
const find = (t, x) => { const l = x.l === 'en' ? t.toLowerCase() : t; for (let i = l.indexOf(x.w), k = 0; i >= 0 && k < 8; i = l.indexOf(x.w, i + 1), k++) { const a = i > 250 ? t.indexOf(' ', i - 250) + 1 : 0, r = gnFind(t.slice(a && a < i ? a : 0, i + 250), x, 90); if (r) return r } return gnFind(t, x, 90) };
const stars = s => s.replace(/<b>|<\/b>/g, '**').replace(/\s+/g, ' ').trim();

/* one line of a file, found in its bytes, because turning a whole file into text takes longer than all the rest */
const UTF = new TextDecoder(), row = (b, n) => { let a = 0; while (n--) a = b.indexOf(10, a) + 1; const e = b.indexOf(10, a); return UTF.decode(b.subarray(a, e < 0 ? b.length : e)) };
const DOCS = 10, MSS = 8;
export async function geniza({ word, start }, env) {
  const he = /[א-ת]/.test(word), w = he ? hebrew(word, 'אלאסכנדריה') : gnFold(clean(word, 60).replace(/["“”]/g, '')), from = startAt(start), P = OWN.p, M = OWN.m;
  if (!he && !/^[a-z]{3,}$/.test(w)) throw new Told('Give one word: at least two Hebrew letters, or three English ones. Phrases can’t be searched here.');
  const x = { w, l: he ? 'he' : 'en' }, d = he ? 'h' : 'e', F = gnForms(x).map(f => [f, he ? byFile(f) : f.slice(0, 2)]).filter(([, k]) => P[d].includes(k)), k = byFile(w), parts = he && !from ? M.parts[k] : null;
  let i = 0; if (parts) while (i + 1 < parts.length && parts[i + 1] <= w) i++;
  const [L, mt] = await Promise.all([spread(F.map(f => f[1]), k => asset(env, `geniza/${d}/${k}.txt`)), parts ? asset(env, `geniza/m/${k}-${i}.txt`) : '']), ids = new Set();
  for (const [f, k] of F) { let n = 0; for (const s of gnLine(L.get(k), f, ' ').split(',')) if (s) ids.add(n += parseInt(s, 36)) }
  const all = [...ids].sort((a, b) => a - b), more = all.length ? page(all.length, from, DOCS) : {}, now = all.slice(from, from + DOCS), D = await spread(now.map(n => Math.floor(n / P.per)), f => asset(env, `geniza/d/${f}.txt`, 2));
  const docs = now.map(n => { const [id, type, shelf, date, about, text, by, english] = JSON.parse(row(D.get(Math.floor(n / P.per)), n % P.per));
    const hit = he ? [['transcription', text], ['description', about]] : [['description', about], ['translation', english]], [where, t] = hit.map(([a, t]) => [a, t && find(t, x)]).find(a => a[1]) || [];
    return { shelfmark: shelf, type: type || 'Document', date: gnDate(date), ...(t ? { found_in: where, excerpt: stars(t) } : {}), ...(where !== 'description' && about ? { about: gnShort(about, 160) } : {}), ...(where !== 'description' && by ? { edited_by: gnShort(by, 100) } : {}), link: `https://geniza.princeton.edu/en/documents/${id}/` } });
  const v = mt ? gnLine(mt, w, '\t').split('\t') : [''], computer = he && !from ? v[0] ? { manuscripts: +v[0], pages: +v[1], examples: v.slice(2, 2 + MSS).map(r => { const [id, a, b, c] = r.split('~'); return { excerpt: `${a} **${b}** ${c}`.trim(), link: `https://www.nli.org.il/en/manuscripts/NNL_ALEPH${id}` } }), note: 'Read by software, not by people, so words can be wrong. Only a few examples are kept.' } : { manuscripts: 0, note: `Words found in fewer than ${M.floor} manuscripts are left out here, so this does not mean the word is absent.` } : null;
  return { word: w, scholars_documents: { documents: all.length, listed: docs, ...more }, ...(computer ? { computer_read_manuscripts: computer } : {}),
    how_to_read: `The two parts are separate and overlap, so never add them up. scholars_documents: ${P.docs.toLocaleString('en')} records, of which ${P.transcribed.toLocaleString('en')} have a transcription, so a Hebrew word can only be found in those. ${he ? 'Finds the word with or without a prefix. Much of it is Judaeo-Arabic, where a Hebrew spelling can be an Arabic word.' : 'English searches the descriptions and translations.'} The list is not in date order. These numbers are not part of word_over_time.`,
    credit: 'Princeton Geniza Project (CC BY-NC 4.0)' + (he ? '; MiDRASH automatic transcriptions (CC BY 4.0), doi.org/10.5281/zenodo.17734473' : ''), site: site(w) };
}

const LINES = 20;
export async function scrolls({ word, kind, include_filled_in, start }, env) {
  const w = hebrew(word, 'יחד'), M = OWN.s, k = byFile(w), from = startAt(start), L = M.h.includes(k) ? gnLine(await asset(env, `scrolls/h/${k}.txt`), w, ' ') : '', link = site(w);
  let i = 0, s = 0; const hits = [];
  if (L) for (const h of L.split(',')) { const [d, ...p] = h.split('.'); i += parseInt(d, 36); while (s + 1 < M.s.length && M.s[s + 1][3] <= i) s++; const a = p.map(x => parseInt(x, 36)); hits.push({ i, s, at: a.map(x => Math.floor(x / 3)), best: Math.min(...a.map(x => x % 3)) }) }
  if (!hits.length) return { word: w, lines: 0, note: 'Not found in the scrolls in this spelling. Scroll spelling is often fuller, with an extra ו or י, so another spelling may be there.', site: link };
  const real = hits.filter(h => h.best < 2), count = b => { const H = real.filter(h => M.s[h.s][2] === b); return { lines: H.length, scrolls: new Set(H.map(h => h.s)).size } }, by = new Map();
  const want = kind === 'bible copies' ? 1 : kind === 'other writings' ? 0 : null, list = (include_filled_in ? hits : real).filter(h => want === null || M.s[h.s][2] === want);
  for (const h of real) if (want === null || M.s[h.s][2] === want) by.set(h.s, (by.get(h.s) || 0) + 1);
  const now = list.slice(from, from + LINES), more = list.length ? page(list.length, from, LINES) : {}, T = await spread(now.map(h => Math.floor(h.i / M.per)), f => asset(env, `scrolls/t/${f}.json`, 1));
  const name = s => { const [a, b] = M.s[s]; return b ? `${a} (${b})` : a };
  return { word: w, other_writings: count(0), bible_copies: count(1), lines_where_editors_filled_the_word_in: hits.length - real.length,
    ...(from ? {} : { most_lines: [...by].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, 10).map(([s, n]) => ({ scroll: name(s), lines: n })) }), lines_in_this_list: list.length,
    listed: now.map(h => { const l = T.get(Math.floor(h.i / M.per))[h.i % M.per], S = M.s[h.s]; return { scroll: name(h.s), ...(S[4] ? { found_at: S[4] } : {}), kind: S[2] ? 'bible copy' : 'other writing', place: dsWhere(l), word_survives: ['fully', 'in part', 'no, filled in by editors'][h.best], text: dsPlain(l[3].split(' ').map((t, n) => h.at.includes(n) ? `<b>${t}</b>` : t).join(' ')).replace(/<b>|<\/b>/g, '|').replace(/\|/g, '**') } }), ...more,
    how_to_read: 'Finds the word with or without a prefix, or in any form when a dictionary form is given. **Stars** mark the word. In the text, [ ] was filled in by modern editors, { } was crossed out by the scribe, ◦ is an unreadable letter and … a gap. The counts leave out words that editors filled in completely. Most scrolls date from about the 3rd century BCE to the 1st century CE; single scrolls are not dated here. "CD" is the Damascus Document in medieval copies from the Cairo Geniza, though older copies were found at Qumran. These lines are not part of word_over_time.',
    credit: 'Transcriptions by Martin Abegg, from the ETCBC Dead Sea Scrolls dataset, github.com/ETCBC/dss (CC BY-NC 4.0)', site: link };
}

const VERSES = 25, AB = 'אבגדהוזחטיכלמנסעפצקרשת', FIN = { 'ך': 'כ', 'ם': 'מ', 'ן': 'נ', 'ף': 'פ', 'ץ': 'צ' };
const BOOKS = []; { let n = 0; for (const [t, , sec, , , ch] of OWN.b) { const at = n; for (const c of ch) n += c; BOOKS.push({ t, sec, ch, at, end: n }) } }
const bookOf = v => { let a = 0, b = BOOKS.length - 1; while (a < b) { const m = a + b + 1 >> 1; if (BOOKS[m].at <= v) a = m; else b = m - 1 } return BOOKS[a] };
const refOf = v => { const b = bookOf(v); let n = v - b.at, c = 0; while (n >= b.ch[c]) n -= b.ch[c++]; return `${b.t} ${c + 1}:${n + 1}` };
export async function tanakh({ word, dictionary_word, book, start }, env) {
  const w = hebrew(word, 'חסד'), from = startAt(start), t = await asset(env, `words/f/${AB.indexOf(FIN[w[0]] || w[0])}.json`), key = JSON.stringify(w) + ':', at = t.indexOf(key), link = site(w, { view: 'visual' });
  if (at < 0) return { word: w, verses: 0, note: 'This spelling is not in Tanakh. Try the dictionary form, or a form as Tanakh spells it.', full_charts: link };
  const hits = JSON.parse(t.slice(at + key.length, t.indexOf(']]', at) + 2)), W = await spread(hits.map(h => h[0]), f => asset(env, `words/w/${f}.json`, 1)), C = hits.map(([f, i, n]) => ({ id: f + '.' + i, times: n, ...W.get(f)[i] }));
  const x = dictionary_word ? C.find(c => c.id === dictionary_word) : C[0]; if (!x) throw new Told('dictionary_word has to be an id from could_also_be: ' + C.map(c => `${c.id} (${c.h}, ${c.g})`).join('; '));
  const V = new Map(); let v = 0; for (let j = 0; j < x.o.length; j += 2) { v += x.o[j]; const a = V.get(v); if (a) a.push(x.o[j + 1]); else V.set(v, [x.o[j + 1]]) }
  let all = [...V.keys()].sort((a, b) => a - b); const by = new Map(); for (const v of all) { const b = bookOf(v).t; by.set(b, (by.get(b) || 0) + 1) }
  const total = all.length, B = book ? BOOKS.find(b => b.t.toLowerCase() === clean(book, 40).toLowerCase()) : null; if (book && !B) throw new Told('Books are named as on Sefaria: ' + BOOKS.map(b => b.t).join(', ') + '.');
  if (B) all = all.filter(v => v >= B.at && v < B.end);
  const now = all.slice(from, from + VERSES), more = all.length ? page(all.length, from, VERSES) : {}, T = await spread(now.map(v => Math.floor(v / 50)), f => asset(env, `words/t/${f}.json`, 1)), forms = []; for (let i = 0; i < x.f.length && forms.length < 40; i += 2) forms.push(`${x.f[i]} ${x.f[i + 1]}`);
  return { word: w, dictionary_form: x.h, meaning: x.g, part_of_speech: x.p, ...(x.a ? { aramaic: true } : {}), verses: total, times: x.o.length / 2,
    ...(from ? {} : { written_forms: forms.join(', ') + (x.f.length / 2 > forms.length ? `, and ${x.f.length / 2 - forms.length} more` : ''), verses_by_book: Object.fromEntries(by) }),
    ...(C.length > 1 ? { could_also_be: C.filter(c => c !== x).map(c => ({ id: c.id, dictionary_form: c.h, meaning: c.g, part_of_speech: c.p, ...(c.a ? { aramaic: true } : {}), verses: c.n, times_with_this_spelling: c.times })) } : {}),
    ...(B ? { only_in: B.t, verses_in_this_book: all.length } : {}),
    listed: now.map(v => { const on = new Set(V.get(v)); let i = 0; const ref = refOf(v); return { ref, text: T.get(Math.floor(v / 50))[v % 50].split(/([ ־])/).map(w => /^[ ־]$/.test(w) ? w : on.has(i++) ? `**${w}**` : w).join(''), link: sefaria(ref) } }), ...more,
    how_to_read: 'Counts verses, each once, in the order of Tanakh. Every form of this dictionary word is included, with prefixes and endings, and other words that only look like it are not. If could_also_be lists another word that fits what was asked, say so. For the Bible, prefer these counts to word_over_time, which goes by spelling. A verse with several forms of the word counts once.',
    credit: 'Word data: Open Scriptures Hebrew Bible and MACULA Hebrew (CC BY 4.0)', full_charts: link };
}
