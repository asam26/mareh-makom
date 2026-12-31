"""Makes charts.json: a corpus and years for the texts that don't come from Sefaria, so that the charts can count them.
usage: python3 build.py <folder of built sources> <Dicta's books.json>     (see README.md here)"""
import collections, csv, gzip, json, os, sys
import numpy as np
SRC, LIST = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
tsv = lambda f: list(csv.DictReader(open(f'{HERE}/{f}', encoding='utf8'), delimiter='\t', quoting=csv.QUOTE_NONE))
num = lambda s: int(s) if s else None
AUTHORS = {r['author']: (num(r['born']), num(r['died'])) for r in tsv('authors.tsv')}
# authors whose years Claude, an AI model, gave from general knowledge
CLAUDE = {r['author'] for r in tsv('authors.tsv') if r['source'] == 'claude'}
BOOKS = {r['volume']: (int(r['from']), int(r['to'])) for r in tsv('books.tsv')}
# Dicta's own labels -> the corpus a volume is counted in. Commentaries on Maimonides are Halakhah, as at Sefaria
CORPORA = ['Responsa', 'Talmud Commentary', 'Halakhah', 'Chasidut', 'Tanakh Commentary', 'Mishnah Commentary', 'Kabbalah', 'Jewish Thought', 'Homilies', 'Other rabbinic works']
LABEL = {'Talmud': 'Talmud Commentary', 'Tanakh': 'Tanakh Commentary', 'Rambam': 'Halakhah', 'Jewish Thought and Ethics': 'Jewish Thought', 'Miscellaneous': 'Other rabbinic works', 'General Topics': 'Other rabbinic works'}


def corpus(label, sub):
    if label == 'Rabbinic Literature':
        return 'Talmud Commentary' if 'Yerushalmi' in sub else 'Mishnah Commentary'
    return LABEL.get(label, label)


def years(volume, author, printed):
    """the book's own years when Sefaria has the same book; else the author's years as an adult; never after this copy was printed"""
    if volume in BOOKS:
        return BOOKS[volume]
    born, died = AUTHORS.get(author, (None, None))
    if not (born or died):
        return None, None
    a, z = born + 25 if born else died - 35, died or born + 60
    if printed:
        a, z = min(a, printed - 5 if not born else a), min(z, printed)
    return a, max(a, z)


def lengths(folder):
    """words of each passage (at most 255 are recorded), scaled to the source's total; and its year column, if it has one"""
    M, out, cols = json.load(open(f'{SRC}/{folder}/meta.json')), [], []
    for k in range((M['passages'] - 1 >> 16) + 1):
        b = open(f'{SRC}/{folder}/d/{k}.bin', 'rb').read()
        b = gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
        c, m = M.get('cols') or [], int.from_bytes(b[:4], 'little')
        h = 8 if c else 4
        out.append(np.frombuffer(b, np.uint8, m, h).astype(float))
        if c:
            s, n = h + m + -m % 4, int.from_bytes(b[4:8], 'little')
            cols.append(np.frombuffer(b, np.uint32, m * len(c), s + 8 * n).reshape(len(c), m))
    L = np.concatenate(out)
    return M, L * (M['words'] / L.sum()), {k: np.concatenate([x[i] for x in cols]).astype(np.int32) for i, k in enumerate(M.get('cols') or [])}


def by_year(L, Y):
    n = collections.Counter()
    for w, y in zip(L, Y):
        n[y] += w
    return [[y, round(w)] for y, w in sorted(n.items(), key=lambda x: (x[0] is None, x[0]))]


def books(folder):
    M, L, _ = lengths(folder)
    B = M['books']
    ends = [b['first'] for b in B[1:]] + [M['passages']]
    return [(b, float(L[b['first']:e].sum())) for b, e in zip(B, ends)]


def main():
    info, vol, out, ai = {x['fileName']: x for x in json.load(open(LIST, encoding='utf8'))}, {}, {}, []
    for b, w in books('dicta'):
        d = info[b['key']]
        vol[b['key']] = [CORPORA.index(corpus(b['k'], d.get('subcategoryEnglish') or '')), *years(b['key'], d.get('author', ''), b.get('p')), round(w)]
        if d.get('author') in CLAUDE and b['key'] not in BOOKS and vol[b['key']][1] is not None:
            ai.append(b['t'].replace('/', ' '))
    B = books('benyehuda')
    out['by'] = by_year([w for _, w in B], [b.get('y') for b, _ in B])
    by = collections.Counter()
    for b, w in B:
        by[b['a']] += w
    # Bible copies are the Tanakh again, so only the other scrolls count
    out['dss'] = [[-100, round(sum(w for b, w in books('scrolls') if b['k'] != 'Bible copies'))]]
    _, L, C = lengths('inscriptions')
    out['iip'] = by_year(L, [int(y) or None for y in C['y']])
    M, L, _ = lengths('geniza')
    at = json.loads(gzip.decompress(open(f'{SRC}/geniza/c/0.bin', 'rb').read()))
    Y = json.load(open(f'{HERE}/../geniza/p/years.json'))
    out['gen'] = by_year(L, [Y[i] or None if i is not None and i < len(Y) else None for i in at])
    json.dump({'corpora': CORPORA, 'dicta': vol, 'words': out, 'authors': {a: round(w) for a, w in by.items() if w >= 1000}, 'ai': sorted(ai)}, open(f'{HERE}/charts.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    n = [v for v in vol.values() if v[1] is not None]
    print(f"Dicta: {len(n)} of {len(vol)} volumes dated, {sum(v[3] for v in n) / sum(v[3] for v in vol.values()):.0%} of the words")
    for k, v in out.items():
        print(k, sum(w for _, w in v), 'words, undated', sum(w for y, w in v if y is None), v[:3], v[-3:])


main()
