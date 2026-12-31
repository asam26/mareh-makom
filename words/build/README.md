# Word pages

`data/<word>.json` holds one page each. Claude, an AI model, wrote the text (`gloss`, `title`, `description`, `intro`, `found`, `centNote`, and the notes in `phrases` and `taught`), and no scholar has checked it. The numbers come from Sefaria's search. The pages say so at the top. When a scholar reviews one, record who and when in its `by` line.

`node build.mjs` makes the pages.
