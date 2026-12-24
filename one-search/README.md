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
