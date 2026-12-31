# Estimated places and dates

Sefaria records where a book was written for 56% of its books, and when for 81%. `data/estimates.json` fills in most of the rest with educated guesses. Recorded values stay in `data/catalog.json`, which this never changes. The estimates are for the Time period and Place filter, and must be labeled as estimates. They are not used in the timeline or the other charts.

## Who made these values

No scholar chose or reviewed any of them. AI (Claude) wrote `authors.tsv`, `titles.tsv` and the rules in `build.py`, in December 2026. Each value is one of three kinds:

| Kind | What it means | Places | Dates |
|---|---|---|---|
| `claude` | AI estimate from Claude's general knowledge. No source was checked | 192 | 54 |
| `claude+sefaria` | AI choice: Claude picked the value using Sefaria's page on the author, its description or its other records. The facts are Sefaria's, the choice is AI's | 1,525 | 318 |
| `calculated` | A fixed rule applied to Sefaria's data, with no AI judgment about that book | 1,014 | 783 |

Sefaria's own values are in `data/catalog.json`.

## Files

| File | What it holds |
|---|---|
| `authors.tsv` | Where each author mainly worked. `place_by` and `years_by` say who made the value. Years are filled in only where Sefaria has none or they don't fit |
| `titles.tsv` | Works that need their own answer: anonymous ones, and those whose author Sefaria doesn't list. `basis` is `desc` (Sefaria's description), `title`, `sefaria` (its author pages), `like:` and another work, `author:` and an author, or `knowledge`. `chosen_by` says who made it |
| `build.py` | Makes `data/estimates.json`: `python3 data/estimates/build.py CACHE_DIR` |

If a person corrects or confirms a row, put their name in place of `claude`, and add that kind to `OPEN` in `build.py`.

In `data/estimates.json`, each book has `[[from, to] or 0, "place" or 0, reason for the date, reason for the place]`. The reasons are numbers in `reasons`, a list of sentences that can be shown to readers; `by` gives the kind of each reason, in the same order. Several places are separated by `;`.

How a value is chosen, in this order:

1. The rest of the same work, where Sefaria records it. A row in `titles.tsv` comes before this.
2. The place in `authors.tsv`. A commentary gets its own author's place, never that of the book it explains.
3. For dates, the author's working years: from age 25 (or the last 45 years of life, if the birth year is unknown) until death, or until the book was printed if that was earlier. A book printed since 1950 in the author's lifetime gets the year it was printed.

Books with nothing to go on are left out. To correct a value, edit its row and build again.
