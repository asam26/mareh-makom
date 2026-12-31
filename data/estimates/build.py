#!/usr/bin/env python3
"""Builds data/estimates.json: estimated places and dates for books whose own are missing in data/catalog.json.

  python3 data/estimates/build.py CACHE_DIR

CACHE_DIR keeps what is downloaded (Sefaria's export schemas and author pages, about 7,000 small files), so a second run is quick.
Corrections go in authors.tsv (one row per author) or titles.tsv (one row per work); see README.md.
"""
import collections, hashlib, json, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.dirname(HERE)
CACHE = sys.argv[1]; NOW = 2026
os.makedirs(CACHE, exist_ok=True)

def get(url, trim=()):
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + '.json')
    if os.path.exists(f): return json.load(open(f))
    for k in range(3):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'marehmakom-build/1.0'}), timeout=60).read()); break
        except Exception:
            if k == 2: raise
    for t in trim: d.pop(t, None)
    json.dump(d, open(f, 'w'), ensure_ascii=False); return d

def rows(name):
    L = [l.rstrip('\n').split('\t') for l in open(os.path.join(HERE, name), encoding='utf-8')]
    return [dict(zip(L[0], r + [''] * len(L[0]))) for r in L[1:]]

books = json.load(open(os.path.join(DATA, 'catalog.json')))['books']
def schema(t):
    try: return t, get('https://storage.googleapis.com/sefaria-export/schemas/' + urllib.parse.quote(t.replace(' ', '_') + '.json'), ('schema', 'alts'))
    except Exception as e: return t, {'missing': str(e)}
with ThreadPoolExecutor(24) as p: D = dict(p.map(schema, books))
bad = [t for t in D if 'missing' in D[t]]
if bad: sys.exit(f'{len(bad)} schemas could not be read, e.g. {bad[:3]}')
AU = {t: [a['slug'] for a in d.get('authors') or []] for t, d in D.items()}
NAME = {a['slug']: a['en'] for d in D.values() for a in d.get('authors') or []}   # as Sefaria spells them
need = [t for t, v in books.items() if len(v) < 2 or not v[0]]
atab = {r['author']: r for r in rows('authors.tsv')}
ttab = {r['title']: r for r in rows('titles.tsv')}
slugs = sorted({s for t in books for s in AU[t]} | {r['basis'][7:] for r in ttab.values() if r['basis'].startswith('author:')})
with ThreadPoolExecutor(8) as p: T = dict(zip(slugs, p.map(lambda s: get('https://www.sefaria.org/api/v2/topics/' + urllib.parse.quote(s) + '?annotate_links=0', ('refs',)), slugs)))

name = lambda s: NAME.get(s) or T[s].get('en') or s
prop = lambda s, k: ((T[s].get('properties') or {}).get(k) or {}).get('value')
series = lambda t: (D[t].get('collective_title') or {}).get('en') or t
# Who made each value. AI: Claude's general knowledge, no source checked. READ: Claude chose it from what Sefaria says. CALC: a fixed rule applied to Sefaria's data.
AI, READ, CALC = 'claude', 'claude+sefaria', 'calculated'
OPEN = {AI: 'AI estimate (Claude), from general knowledge, no source checked: ', READ: 'AI choice (Claude), based on Sefaria: ', CALC: 'Calculated from Sefaria’s data: '}
reasons = []; by = []; ridx = {}
def why(kind, s):
    s = OPEN[kind] + s
    if s not in ridx: ridx[s] = len(reasons); reasons.append(s); by.append(kind)
    return ridx[s]

recorded = collections.defaultdict(collections.Counter)      # author -> places Sefaria records for their books
serP, serD = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for t, v in books.items():
    if len(v) > 1:
        serP[series(t)][v[1]] += 1
        for s in AU[t]: recorded[s][v[1]] += 1
    if v[0]: serD[series(t)][tuple(v[0])] += 1

def aPlace(s):
    r = atab.get(s) or {}; p = r.get('place')
    if not p: return None
    if set(recorded[s]) == {p}: return p, CALC, f'its other books by {name(s)} are recorded as from {p}.'
    if r['place_by'] == AI: return p, AI, f'where {name(s)} worked.'
    return p, READ, f'where {name(s)} worked, from its page on the author or its records of the author’s other books.'

def aLife(s):
    r = atab.get(s) or {}
    if r.get('born') and r.get('died'): return int(r['born']), int(r['died']), 0
    b, d = prop(s, 'birthYear'), prop(s, 'deathYear')
    try: b = int(b) if b not in (None, '') else None; d = int(d) if d not in (None, '') else None
    except ValueError: return None
    return (b, d, 1) if b or d else None
def aYears(s):
    L = aLife(s)
    if not L: return None
    b, d, sef = L
    lo = b + 25 if b is not None else d - 45
    hi = d if d is not None else (NOW if b > 1925 else b + 70)
    return (min(lo, hi), hi, sef, b is not None, d is not None)

def date(t, au):
    pub = (D[t].get('pubDate') or [None])[0]; pub = pub if isinstance(pub, int) and pub > 1400 else None
    R = [(s, aYears(s)) for s in au]; R = [(s, r) for s, r in R if r]
    if not R:
        if pub and pub >= 1990 and au: return [pub, pub], CALC, 'the year this edition was printed.'
        return None
    lo, hi = max(r[0] for _, r in R), min(r[1] for _, r in R)
    if lo > hi: s, r = R[0]; lo, hi = r[0], r[1]; R = R[:1]
    kind = CALC if all(r[2] for _, r in R) else AI
    if pub and pub >= 1950 and lo <= pub <= hi + 1: return [pub, pub], CALC, 'the year this edition was printed, in the author’s lifetime.'
    capped = pub and lo <= pub < hi
    n = ' and '.join(name(s) for s, _ in R)
    return [lo, pub if capped else hi], kind, f'the working years of {n}, ' + ('from age 25' if R[0][1][3] else 'the last 45 years of life') + (' until the book was printed.' if capped else '.')

out = {}
S = {'knowledge': 'where or when this work was written.', 'desc': 'its description of this work.', 'title': 'the title of this work.', 'like': 'the standard Tosefta, which it places and dates.', 'sefaria': 'its pages on the authors.'}
def estimate(t, wantP, wantD, use=True):
    """Place and date for one book, each as (value, who made it, reason). With use=False the book's own series is left out, to test the author method."""
    P = Y = None; c = series(t); au = AU[t]; r = ttab.get(t) or ttab.get(c) or {}; src = r.get('basis', ''); named = src.startswith('author:')
    if named: au = [src[7:]]
    if use:
        if src.startswith('like:') and src[5:] in books:
            k = src[5:]; v = books[k]
            if len(v) > 1: P = v[1], READ, f'taken to be from the same place as {k}, recorded as {v[1]}.'
            if v[0]: Y = list(v[0]), READ, f'taken to be from the same time as {k}.'
        if src.startswith('like:') and src[5:] in ttab: r = ttab[src[5:]]; src = r['basis']
        if r.get('place') and not P: P = r['place'], r['chosen_by'], S[src]
        if r.get('from') and not Y: Y = [int(r['from']), int(r['to'])], r['chosen_by'], S[src]
        if not P and len(serP[c]) == 1: p = next(iter(serP[c])); P = p, CALC, f'the other parts of this work are recorded as from {p}.'
        if not Y and len(serD[c]) == 1 and c != t: Y = list(next(iter(serD[c]))), CALC, 'the other parts of this work have this date.'
    a = next((x for x in map(aPlace, au) if x), None) if not P else None
    d = date(t, au) if not Y else None
    # where Sefaria names no author, who wrote it is Claude's choice too
    if named: a, d = [x and (x[0], READ if x[1] == CALC else x[1], x[2] + ' Sefaria lists no author; Claude matched the work to this one.') for x in (a, d)]
    P = P or a; Y = Y or d
    return P if wantP else None, Y if wantD else None

if __name__ == '__main__':
    for t in need:
        v = books[t]; P, Y = estimate(t, len(v) < 2, not v[0])
        if P or Y: out[t] = [[min(Y[0]), max(Y[0])] if Y else 0, P[0] if P else 0, why(*Y[1:]) if Y else 0, why(*P[1:]) if P else 0]
    json.dump({'about': 'Estimates, not scholarship. AI (Claude) chose many of them and no scholar has reviewed them. See data/estimates/README.md', 'books': out, 'reasons': reasons, 'by': by}, open(os.path.join(DATA, 'estimates.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    np, nd = sum(len(v) < 2 for v in books.values()), sum(not v[0] for v in books.values())
    ep, ed = sum(bool(x[1]) for x in out.values()), sum(bool(x[0]) for x in out.values())
    N = len(books)
    for i, k in ((1, 'places'), (0, 'dates')): print(k, dict(collections.Counter(by[x[3 if i else 2]] for x in out.values() if x[i])))
    print(f'places: {N-np} recorded + {ep} estimated = {(N-np+ep)/N:.0%}; {np-ep} still missing')
    print(f'dates:  {N-nd} recorded + {ed} estimated = {(N-nd+ed)/N:.0%}; {nd-ed} still missing')
