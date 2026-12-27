# Mareh Makom for AI assistants (test)

A small MCP server that lets an assistant such as Claude ask Mareh Makom three things. It leaves finding and quoting texts to Sefaria's own MCP.

- `word_over_time`: a word's passages by century and era, corrected for how much writing survives, with top corpora, top books and the earliest passages.
- `how_translators_render`: the English words each translation of the Bible and the Mishnah uses for a Hebrew word, and the verses where they differ most.
- `trace_passage`: the closest places a quotation reappears, oldest first. A quick look at about 10 places; the link runs the full trace on the site.

Every answer links to marehmakom.org. Nothing is stored and there are no accounts.

## How it fits Cloudflare's free plan

The free plan allows 10 ms of computing and 50 outside lookups per question (waiting for Sefaria doesn't count), and 100,000 questions a day. So `build.mjs` works out the translation answers ahead of time, tables are read when the Worker starts, and tracing compares only the likeliest passages. The site's full trace needs 100 to 550 ms, which is why it stays in the browser.

It searches Sefaria without the site's API key, which only works from marehmakom.org. Sefaria turns away bursts of searches, so a busy server may be told to wait.

## Run it

`npm run build` makes `src/gen/` and `public/` from `../index.html` and `../data/`. Run it again after changing either.

`npm i --no-save miniflare@4 @modelcontextprotocol/sdk esbuild && npm test` runs the Worker in Cloudflare's runtime with the official MCP client and prints the computing time of each question (`-- --show` prints the answers).

`npm run deploy` publishes it. The address is `/mcp` on the Worker.
