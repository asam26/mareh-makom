# Mareh Makom for AI assistants (test)

A small MCP server that lets an assistant such as Claude ask Mareh Makom a few things. It leaves finding and quoting texts to Sefaria's own MCP. How to connect it, with questions to try: `connect/` ([marehmakom.org/connect](https://marehmakom.org/connect/)). That page isn't linked from the home page or listed in `sitemap.xml` while the server is a test; do both when it's ready to share.

- `word_over_time`: a word's passages by century and era, corrected for how much writing survives, with top corpora, top books and the earliest passages.
- `list_passages`: the passages behind one of those numbers, oldest first, 40 at a time, for any stretch of years, corpus or book. Sefaria is asked for the years the batch falls in, so a list of any length can be read to its end.
- `compare_two_words`: two words side by side, by century and by type of text.
- `who_quotes`: later works that quote or link to a passage, earliest first, and the earlier ones it draws on, from Sefaria's links.
- `check_quotation`: does a cited place exist, is the wording there, and if not, where is it? The site's own comparison, one quotation at a time. "Not found" never means invented, and "found" never means understood correctly.
- `every_form_in_tanakh`: every verse with a word in any of its forms, from the site's Bible word data.
- `search_dead_sea_scrolls`: scroll lines with a word, marking what survives and what editors filled in.
- `search_cairo_geniza`: documents transcribed or described by scholars, plus a few examples from manuscripts read by a computer.
- `how_translators_render`: the English words each translation of the Bible and the Mishnah uses for a Hebrew word, and the verses where they differ most.
- `trace_passage`: the closest places a quotation reappears, oldest first. A quick look at about 10 places; the link runs the full trace on the site.

Dates are Sefaria's: a book is placed at the first year it could be from, and answers show the whole stretch of years, how far each century's count could move, and a warning where scholars date a book quite differently.

Every answer links to marehmakom.org. Nothing is stored and there are no accounts.

## How it fits Cloudflare's free plan

The free plan allows 10 ms of computing and 50 outside lookups per question (waiting for Sefaria doesn't count), and 100,000 questions a day. So `build.mjs` works out the translation answers ahead of time, tables are read when the Worker starts, and tracing compares only the likeliest passages. The site's full trace needs 100 to 550 ms, which is why it stays in the browser.

It searches Sefaria without the site's API key, which only works from marehmakom.org. Sefaria turns away bursts of searches, so a busy server may be told to wait.

The Geniza, scroll and Tanakh files are the site's own, copied into `public/` by `build.mjs` (about 13,300 files of the 20,000 allowed; the build stops at 19,000). Princeton Geniza and scroll data are CC BY-NC, so they come out if this ever charges.

## Run it

`npm run build` makes `src/gen/` and `public/` from `../index.html` and `../data/`. Run it again after changing either.

`npm i --no-save miniflare@4 @modelcontextprotocol/sdk esbuild && npm test` runs the Worker in Cloudflare's runtime with the official MCP client and prints the computing time of each question (`-- --show` prints the answers, `-- --only=list_passages` runs one tool).

`npm run deploy` publishes it. The address is `/mcp` on the Worker.
