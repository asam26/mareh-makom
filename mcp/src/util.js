export const SITE = 'https://marehmakom.org/';
export class Told extends Error {} /* an error whose words are meant for the person */
export const clean = (s, max) => { if (typeof s !== 'string' || !s.trim()) throw new Told('Please give some text to look up.'); s = s.replace(/\s+/g, ' ').trim(); if (s.length > max) throw new Told(`That is too long: keep it under ${max} characters.`); return s };
export const sefaria = ref => 'https://www.sefaria.org/' + encodeURI(ref.replace(/ /g, '_').replace(/:/g, '.')).replace(/\?/g, '%3F');
/* a file made by build.mjs: 1 as JSON, 2 as bytes, otherwise as text */
export const asset = async (env, p, as) => { const r = await env.ASSETS.fetch('https://assets.local/' + p); if (r.ok) return as === 1 ? r.json() : as === 2 ? new Uint8Array(await r.arrayBuffer()) : r.text(); await r.body?.cancel(); throw new Error('missing file ' + p) };
export const startAt = v => { if (v == null || v === '') return 0; if (!Number.isInteger(+v) || +v < 0) throw new Told('start has to be the next_start from the last answer.'); return +v };
export const page = (all, from, n) => { if (from && from >= all) throw new Told('That is past the end of the list.'); return from + n < all ? { more: `There are more. Ask again with start: ${from + n}.`, next_start: from + n } : { end_of_list: true } };
