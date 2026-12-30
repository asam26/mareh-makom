# One search, every source

A search engine over ready-made files. The visitor's browser does the searching, so there is no server, database or monthly bill. This folder holds a demo collection; nothing on the main site links to it yet.

- `index.html` the demo page. `engine.js` the search itself (also runs in Node).
- `data/` the demo collection, made by `build/build.py`.
- `build/fetch.py`, `build/find_copies.py`, `build/build.py` download the texts, find Dicta volumes that repeat a Sefaria book, and write the files. `build/test.js` checks the engine against a plain read of every passage.

## Rebuild

    pip install numpy pyarrow
    python3 build/fetch.py SOURCES
    python3 build/find_copies.py SOURCES     # only when Dicta or Sefaria add books
    python3 build/build.py SOURCES data demo # or: SOURCES somewhere-else full
    node build/test.js data

The full collection is too big for this repository; see the pull request for its size.

## Rules it follows

- Sefaria: only editions marked public domain, CC0, CC BY or CC BY-SA. Up to four editions of a book are searched and counted once.
- Ben-Yehuda: only authors known to have died at least 70 full years ago.
- Copies are marked, never removed. A copy is folded under the passage it repeats when both match.
- "With prefixes" finds a word with the usual letters in front (ה, ו, ב, ל and so on). It does not yet find plurals or other forms.
- Hebrew only for now.

## The index with each source in its own files

`openAll` in `engine.js` searches several folders at once and merges the results. Each source is built on its own and can be removed by deleting its folder and its row in `sources.json`.

    pip install numpy numba pyarrow
    bash build/index.sh SOURCES OUT SITE     # download, build, match, check and put together: about 25 minutes

- `build/build.py` makes each source's folder (Sefaria first: the others point to its passage numbers), `build/links.py` matches Geniza pages to passages, `build/check.js` looks the result over, `build/site.py` adds the test page in `build/site/`.
- `.github/workflows/search-index.yml` does all of it on GitHub and uploads the site to Cloudflare Pages, on its own address, whenever these files change on main or when someone presses "Run workflow". It needs the repository secret `CLOUDFLARE_API_TOKEN` (Account > Cloudflare Pages > Edit, nothing else) and does nothing without it.

Built Dec 30, 2026: about 409 million words, about 18,500 files, 2.1 GB, largest file 3 MB. The main site doesn't use it yet.

- A Bible scroll is cut at each verse and joins that verse's result. Other scrolls are cut at each column or fragment, so a phrase is found across lines.
- A phrase is never found across a hole in a scroll or a torn page. Scroll words filled in by editors are left out unless `filled` is set.
- Sefaria passages carry the number of later works that link to them (`data/links/works.txt`).
- Editions that Sefaria marks as translations, such as the Bible in modern Hebrew, are left out when the original is there.
- Geniza pages are matched only to the Bible, Mishnah and Talmud. A page that likely holds the passage joins its result and shares its connections; one that only quotes it links to it. If the page and Sefaria read differently at the word searched for, nothing is shared, since the computer may have misread the page. Checked by hand Dec 30, 2026: 146 of 148 matches right, the other 2 a parallel passage.
