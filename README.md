# Mareh Makom (מראה מקום)

*powered by Sefaria*

Explore a word or phrase across Jewish textual history. Mareh Makom is a single-page research tool built on the public [Sefaria API](https://developers.sefaria.org): count and chart every result, narrow by corpus, book or century, and export the full list or your own curated selection as a CSV.

**Live site:** https://asam26.github.io/mareh-makom/

## Features

- **Search modes:** Exact, Tolerant (ignores vowels and prefixes, allows spelling variants, words nearby in any order) and custom settings for matching and word distance
- **22 languages:** the full library in its original Hebrew and Aramaic, plus Sefaria's translations in 21 languages, with a list of the works covered in each
- **Every result, counted:** the true total even past Sefaria's 10,000-result limit per query
- **Narrow by clicking:** charts of where a term surfaces by corpus and by book, and when it appears by century; click any bar or column to narrow the results
- **Collect every result:** large searches are split by corpus automatically so nothing is left out
- **Cards and concordance views:** browse passages as cards, or scan usage with the matched word aligned in a center column
- **Passage viewer:** Hebrew and translation side by side with search words marked, the whole section, details about the work, and links to Sefaria
- **Curate as you read:** tag passages relevant, tangential or irrelevant and add notes; tagged searches save automatically under My projects
- **Export:** all results or only your tagged passages as CSV, or copy them into a spreadsheet
- **Method note:** a citation-ready paragraph recording the search terms, settings, corpus limits, date and result counts

## How it works

No build step and no server: `index.html` is the whole site, and every search goes straight from the visitor's browser to Sefaria. Settings and projects are saved only in each visitor's browser, until they clear its browsing data; use **Back up all** under My projects to keep a copy.

## About

An independent project, not affiliated with or endorsed by Sefaria. Each text keeps the license of its version on Sefaria.
