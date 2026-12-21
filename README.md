# Mareh Makom (מראה מקום)

*powered by Sefaria*

Explore a word or phrase across Jewish textual history. Mareh Makom is a single-page research tool built on the public [Sefaria API](https://developers.sefaria.org): count, chart and map every result, narrow them by corpus, book or century, and tag, annotate and export what you need.

**Live site:** https://marehmakom.org/

## Features

- **Advanced search:** by default a search ignores vowels and prefixes, allows spelling variants and finds the words nearby in any order; Advanced search (below the search box) switches to exact matching, an exact phrase, a different word distance, or anywhere in the same passage, and explains how to combine words and what counts as a passage
- **Combining words:** put a phrase in quotes to find it exactly, join words with AND to find them anywhere in the same passage, with NEAR/5 (any number) to find them within that many words of each other, with OR (up to three words) to find any of them, or with NOT to leave out passages that also have a second word. Sefaria has no Boolean search, so OR and NOT counts are worked out exactly from Sefaria's counts for each word and for the passages that share them, and the lists are merged or filtered in the browser. Searches with AND or NEAR also list the books that use every word, even when the words never meet in one passage, with each word's count; click a book to narrow to it. Advanced search explains each with examples you can tap
- **Beta feedback:** a Beta label sits by the name. A short anonymous form (how useful, what it's used for, what to change, and an email only if the visitor wants a reply) is at the bottom of the About page. It also appears once as a small popup after about 3 minutes on the site and two searches, and never again after it's closed or sent. Replies are sent with [Web3Forms](https://web3forms.com) to the site's maker; its access key in `index.html` is public by design
- **About page:** the logo or the footer's About link (or marehmakom.org/#about) explains what the site is and what the numbers mean: what one result is, how counts and OR/NOT totals are made, which cards use a sample, how books are dated and placed, why numbers change, and how to cite a result. "How these numbers work" under the result count opens it at that part (#numbers)
- **Search in a book, section or century:** the Search in button next to Advanced search looks up any book or section of the library (English or Hebrew titles) or a century, and shows seven matches. Typing `IN` works too, as in `חסד IN Talmud` or `חסד IN 12th century`, and suggests the closest name when one is misspelled. Books and sections are limited by Sefaria itself; a century goes by each book's date, like the century timeline, so undated books drop out. The choices show as chips by the search box and stay until removed
- **22 languages:** the full library in its original Hebrew and Aramaic, plus Sefaria's translations in 21 languages, with a clickable list of the works covered in each
- **Every result, counted:** the true total even past Sefaria's 10,000-result limit per query
- **Narrow the results:** find a book, choose a corpus, book or century from menus, or (in See patterns) click any block or column of the charts; a century loads every passage from that century
- **Find passages and See patterns:** Find passages lists and exports the passages, with menus to narrow by corpus, book or century. See patterns charts the results right away and offers to map how the passages cite one another, with a time estimate first
- **Where and when it appears (See patterns):** a treemap of corpora and their books, which can also be shown as rings (tap a ring to open it into its sections and books) or as a ranking per 100,000 words, so long texts don't come first just for being long; and a column chart by century or by traditional era (Biblical, Second Temple, Tannaim, Amoraim, Geonim, Rishonim, Acharonim, Modern); click to narrow
- **How the word is used (See patterns):** usage relative to how much text survives from each period (measured against a very common word); how usage moves between corpora over time; the earliest appearance in each corpus; a timeline of when the books that use it were written; common phrases and nearby words, overall and by era, as a list or a word cloud; the word forms the search matched; a map of where the books were written, with a button for each period and dots you can click to see the books written there; ribbons that follow every result from its corpus to the period and region its book was written in; for results in the Torah, how they spread over the 54 weekly portions, as counts or per 100 verses; the themes Sefaria’s curators have tagged on these passages; the passages most taught today, counted by public source sheets; usage clusters that group passages by the words around the match; and, when the search is limited to one book, a chapter-by-chapter (or page-by-page) map of where in the book it appears. Ranked lists show the top seven, with a button to show the rest. Each card loads its data only when you scroll to it, shows what it's loading and about how long it will take, and can be hidden (the choice is kept in your browser; a hidden card loads nothing until you show it again). Hidden cards leave the page, the others close up to fill the space, and a Hidden charts strip at the top brings any of them back
- **Gematria (See patterns):** the value of each Hebrew word in the search and the total for a phrase, in Standard, Gadol or Katan counting, with every word in Sefaria's Hebrew library that has the same value, ranked by how often it's used (as written or without prefixes, as a list or a word cloud); click a word to search for it. It appears only for searches with Hebrew letters
- **How the passages cite one another (See patterns):** a summary of key findings (passages mapped, connections, most-cited passage, busiest path between corpora, peak century of citing); an arc timeline of citations across time (drag to zoom to a period, click a dot for details); the most-cited passages or books; and a flow chart of which corpora cite which, where clicking a corpus opens it into its books. Filter by link type (citations, quotations, commentary, parallel passages, quotations found by software), hide corpora from the legend, or click a band to see one path. A side panel shows each passage with who cites it and can trace it back to its earliest source
- **Saved maps:** links already looked up are kept in the browser, so repeat and narrowed searches are fast, and each finished map is saved under My searches to reopen instantly
- **Run on all results (See patterns):** cards that read a sample of passages (phrases, nearby words, word forms, the chapter strip and usage clusters) can run on every result. Each shows the number of requests and the time it will take before it starts, runs gently with a Stop button, stops at 40,000 results, and keeps the result in the browser for 7 days. Themes can then be looked up for every chapter. The book and map cards can show every book, with dates and places from a catalog built from Sefaria's export.
- **Visual exports:** every chart has its own Export menu: an image (PNG or SVG, in light or dark colors) captioned with the search, its settings, the date and its source, ready to cite, and the data behind it as CSV. The connection map also exports as CSV, as a GraphML network for Gephi, and with a method note
- **Collect every result:** large searches are split by corpus automatically so nothing is left out
- **Cards and concordance views:** browse passages as cards, or scan usage with the matched word aligned in a center column
- **Passage viewer:** the original beside its translation, including the translation your search matched in, with search words highlighted; the whole section, manuscript images when Sefaria has them, details about the work, links to Sefaria, Previous/Next through all results, every text that cites the passage or that it cites, and links for checking the wording and variants in specialist databases (Ma’agarim, Hachi Garsinan, the Lieberman Institute, Dicta, HebrewBooks, Otzar HaHochma, Bar-Ilan Responsa)
- **Curate as you read:** tag passages relevant, tangential or irrelevant and add notes; tagged searches save automatically under My searches
- **Export:** all results or only your tagged passages as CSV, or copy them into a spreadsheet
- **Method note and shareable links:** a citation-ready paragraph recording the search terms, settings, corpus limits, date, result counts and the kind of text editions searched, and links that reopen exactly the same search

## How it works

No build step and no server: every search goes straight from the visitor's browser to Sefaria. The only other file loaded is the small open-source UMAP library (umap-js, from the jsDelivr CDN), and only when the usage-clusters chart is drawn. The gematria card reads small word-count files from the site's own `data/gematria/` folder, fetched only when needed. Settings and saved searches are kept only in each visitor's browser, until they clear its browsing data; use **Back up all** under My searches to keep a copy.

**Sefaria API key.** Requests carry the site's Sefaria API key in the `x-api-key` header. The key is limited to marehmakom.org in Sefaria's Developer Settings, so it is safe in the page code; Sefaria refuses it from any other address. If Sefaria ever refuses the key, the site carries on without it.

**Usage counts.** On marehmakom.org the site counts visits and feature use with [Umami](https://umami.is): no cookies and nothing that identifies a visitor. It records searches (mode and search term), which charts stay on screen for five seconds or more and for how long, exports, connection maps, opened passages and newly saved searches. The footer's **Don’t count my visits** switch turns counting off in that browser.

| File | Purpose |
|---|---|
| `index.html` | The whole site |
| `CNAME` | Tells GitHub Pages to serve the site at marehmakom.org (do not delete) |
| `favicon.svg` | Browser-tab icon |
| `apple-touch-icon.png` | Icon used when the site is saved to a phone's home screen |
| `preview.png` | Image shown when the link is shared |
| `sefaria-badge-white.png` | Sefaria's "Powered by Sefaria" badge |
| `fonts/` | Frank Ruhl Libre (Latin, Latin Extended, Hebrew) and Public Sans (Latin, Latin Extended) as WOFF2, with their Open Font License files |
| `data/places.json` | Every book and section of Sefaria's library (6,606 books, 1,263 sections) with Hebrew titles, built from the same `schemas/` folder, for Search in |
| `data/catalog.json` | Composition dates and places for every book in Sefaria's library (6,606), built from the `schemas/` folder of Sefaria's export, so the book and map cards need no lookups |
| `data/gematria/` | Word counts for the gematria card: `meta.json` (source, date, thresholds, totals and which file holds each value) and one folder per counting system and form, split by value |

## License, name and credits

The code is released under the MIT License (see `LICENSE`), © 2026 Seven Species LLC. The license covers the code only: the name Mareh Makom™ and the מ logo are not licensed for reuse.

Texts, translations and search results come from Sefaria, and each passage keeps the license of its version. The site also uses [umap-js](https://github.com/PAIR-code/umap-js) (MIT) for usage clusters, book dates and places from the same export (its catalog of all 6,606 books, December 2026), word counts for the gematria card prepared once from Sefaria's bulk export ([Sefaria-Export](https://github.com/Sefaria/Sefaria-Export), December 2026: the Hebrew text of all 6,220 books, words used at least three times, up to 300 per value), map outlines from [world-atlas](https://github.com/topojson/world-atlas) (ISC, from Natural Earth's public-domain data), and the fonts Frank Ruhl Libre and Public Sans (SIL Open Font License; served from the site’s `fonts/` folder, with their licenses).

## About

Powered by Sefaria and [listed in the Powered by Sefaria gallery](https://powered-by.sefaria.org/projects/219-mahre-makom). An independent project, not run by Sefaria. Each text keeps the license of its version on Sefaria.
