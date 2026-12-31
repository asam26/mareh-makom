# Estimated places and dates

Sefaria records where a book was written for 56% of its books, and when for 81%. `data/estimates.json` fills in most of the rest with educated guesses. Recorded values stay in `data/catalog.json`, which this never changes. The estimates are for the Time period and Place filter, and must be labeled as estimates. They are not used in the timeline or the other charts.

| File | What it holds |
|---|---|
| `authors.tsv` | Where each author mainly worked. `born` and `died` are filled in only where Sefaria has no years. `source` is `sefaria` where Sefaria's page gives the place under another spelling |
| `titles.tsv` | Works that need their own answer: anonymous ones, and those whose author Sefaria doesn't list. `source` is `desc` (Sefaria's description), `title`, `like:` and another work, `author:` and an author, or `general` (general knowledge, not looked up) |
| `build.py` | Makes `data/estimates.json`: `python3 data/estimates/build.py CACHE_DIR` |

In `data/estimates.json`, each book has `[[from, to] or 0, "place" or 0, reason for the date, reason for the place]`. The reasons are numbers in `reasons`, a list of sentences that can be shown to readers. Several places are separated by `;`.

How a value is chosen, in this order:

1. The rest of the same work, where Sefaria records it. A row in `titles.tsv` comes before this.
2. The place in `authors.tsv`. A commentary gets its own author's place, never that of the book it explains.
3. For dates, the author's working years: from age 25 (or the last 45 years of life, if the birth year is unknown) until death, or until the book was printed if that was earlier. A book printed since 1950 in the author's lifetime gets the year it was printed.

Books with nothing to go on are left out. To correct a value, edit its row and build again.
