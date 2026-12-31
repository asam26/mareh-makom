#!/usr/bin/env python3
"""Builds data/estimates.json: estimated places and dates for books whose own are missing in data/catalog.json.

  python3 data/estimates/build.py CACHE_DIR

CACHE_DIR keeps what is downloaded (Sefaria's export schemas and author pages, about 7,000 small files), so a second run is quick.
Corrections go in authors.tsv (one row per author) or titles.tsv (one row per work); see README.md.
"""
import collections, hashlib, json, os, re, sys, unicodedata, urllib.parse, urllib.request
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
slugs = sorted({s for t in books for s in AU[t]} | {r['source'][7:] for r in ttab.values() if r['source'].startswith('author:')})
with ThreadPoolExecutor(8) as p: T = dict(zip(slugs, p.map(lambda s: get('https://www.sefaria.org/api/v2/topics/' + urllib.parse.quote(s) + '?annotate_links=0', ('refs',)), slugs)))

name = lambda s: NAME.get(s) or T[s].get('en') or s
prop = lambda s, k: ((T[s].get('properties') or {}).get(k) or {}).get('value')
series = lambda t: (D[t].get('collective_title') or {}).get('en') or t
norm = lambda s: unicodedata.normalize('NFD', str(s).lower().replace('ł', 'l')).encode('ascii', 'ignore').decode()
SAME = {'constantinople': ['istanbul'], 'izmir': ['smyrna'], 'pressburg': ['bratislava'], 'salonica': ['thessaloniki', 'salonika'], 'kaliningrad': ['kalingrad', 'konigsberg'], 'danzig': ['gdansk'],
  'italy': ['italian'], 'poland': ['polish'], 'germany': ['german'], 'spain': ['spanish'], 'lithuania': ['lithuanian'], 'hungary': ['hungarian'], 'galicia': ['galician'], 'france': ['french'], 'state of israel': ['israel'],
  'provence': ['provencal', 'posquieres'], 'krakow': ['cracow', 'crakow'], 'safed': ['tzfat'], 'middle-age france': ['french'], 'middle-age germany': ['german'], 'medzhybizh': ['miedzyboz', 'medzibozh'], 'belz': ['belz'], 'england': ['british'],
  'zhovkva': ['zolkiev'], 'chernivtsi': ['tchernovitz'], 'utena': ['utena'], 'sofia': []}
def words(place):
    out = []
    for part in place.split(';'):
        w = norm(re.split(r'[,/(]', part)[0]).strip(); out += [w] + SAME.get(w, [])
    return [w for w in out if len(w) > 2]

reasons = []; ridx = {}
def why(s):
    if s not in ridx: ridx[s] = len(reasons); reasons.append(s)
    return ridx[s]

recorded = collections.defaultdict(collections.Counter)      # author -> places Sefaria records for their books
serP, serD = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for t, v in books.items():
    if len(v) > 1:
        serP[series(t)][v[1]] += 1
        for s in AU[t]: recorded[s][v[1]] += 1
    if v[0]: serD[series(t)][tuple(v[0])] += 1

def aPlace(s):
    p = (atab.get(s) or {}).get('place')
    if not p: return None
    n = name(s); w = words(p)
    if any(x in norm(q) for q in recorded[s] for x in w): return p, f'Sefaria records other books by {n} as from {p}.'
    text = norm(' '.join(str(x) for x in (prop(s, 'enBio'), (T[s].get('description') or {}).get('en'), prop(s, 'birthPlace'), prop(s, 'deathPlace'), json.dumps(T[s].get('titles'), ensure_ascii=False)) if x))
    if any(x in text for x in w) or atab[s].get('source') == 'sefaria': return p, f'Where {n} lived or worked, going by Sefaria’s page on the author.'
    return p, f'Where {n} is generally known to have worked. Not yet checked against a source.'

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
        if pub and pub >= 1990 and au: return [pub, pub], 'The year this edition was printed. The author is living or recent.'
        return None
    lo, hi = max(r[0] for _, r in R), min(r[1] for _, r in R)
    if lo > hi: s, r = R[0]; lo, hi = r[0], r[1]; R = R[:1]
    if pub and pub >= 1950 and lo <= pub <= hi + 1: return [pub, pub], 'The year this edition was printed, in the author’s lifetime.'
    capped = pub and lo <= pub < hi
    n = ' and '.join(name(s) for s, _ in R)
    src = 'going by Sefaria’s page on the author' if all(r[2] for _, r in R) else 'from general knowledge, not yet checked against a source'
    return [lo, pub if capped else hi], f'The working years of {n}, ' + ('from age 25' if R[0][1][3] else 'the last 45 years of life') + (' until the book was printed' if capped else '') + f', {src}.'

out = {}; stat = collections.Counter()
def estimate(t, wantP, wantD, use=True):
    """Place and date for one book. With use=False the book's own series is left out, to test the author method."""
    P = Y = None; c = series(t); au = AU[t]; r = ttab.get(t) or ttab.get(c) or {}; src = r.get('source', '')
    if src.startswith('author:'): au = [src[7:]]
    if use:
        if src.startswith('like:') and src[5:] in books:
            k = src[5:]; v = books[k]
            if len(v) > 1: P = v[1], f'Same as {k}, which Sefaria records as from {v[1]}.'
            if v[0]: Y = list(v[0]), f'Same as {k}, which Sefaria dates.'
        if src.startswith('like:') and src[5:] in ttab: r = ttab[src[5:]]; src = r['source']
        S = {'general': 'What is generally known about this work. Not yet checked against a source.', 'desc': 'Going by Sefaria’s own description of the book.', 'title': 'Going by the title of the book.', 'like': 'Same as the standard Tosefta, which Sefaria places and dates.', 'sefaria': 'Where the authors lived or worked, going by Sefaria’s pages on them.'}
        if r.get('place') and not P: P = r['place'], S[src]
        if r.get('from') and not Y: Y = [int(r['from']), int(r['to'])], S[src]
        if not P and len(serP[c]) == 1 and sum(serP[c].values()): p = next(iter(serP[c])); P = p, f'Sefaria records the other parts of this work as from {p}.'
        if not Y and len(serD[c]) == 1 and c != t: Y = list(next(iter(serD[c]))), 'Sefaria gives this date for the other parts of this work.'
    if not P: P = next((x for x in map(aPlace, au) if x), None)
    if not Y: Y = date(t, au)
    return P if wantP else None, Y if wantD else None

if __name__ == '__main__':
    for t in need:
        v = books[t]; P, Y = estimate(t, len(v) < 2, not v[0])
        if P or Y: out[t] = [[min(Y[0]), max(Y[0])] if Y else 0, P[0] if P else 0, why(Y[1]) if Y else 0, why(P[1]) if P else 0]
    json.dump({'about': 'Estimates only. See data/estimates/README.md', 'books': out, 'reasons': reasons}, open(os.path.join(DATA, 'estimates.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    np, nd = sum(len(v) < 2 for v in books.values()), sum(not v[0] for v in books.values())
    ep, ed = sum(bool(x[1]) for x in out.values()), sum(bool(x[0]) for x in out.values())
    N = len(books)
    print(f'places: {N-np} recorded + {ep} estimated = {(N-np+ep)/N:.0%}; {np-ep} still missing')
    print(f'dates:  {N-nd} recorded + {ed} estimated = {(N-nd+ed)/N:.0%}; {nd-ed} still missing')
