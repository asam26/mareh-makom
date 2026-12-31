# Dates and corpora for the other sources

The charts in Patterns count Dicta's books, Project Ben-Yehuda, the Cairo Geniza, the Dead Sea Scrolls and the inscriptions next to Sefaria. They need a corpus and years for each, which `charts.json` gives. All of these years are approximate.

| File | What it holds |
|---|---|
| `authors.tsv` | The years of the authors in the Dicta library, and where they come from: `wikidata:` and an item number (CC0), `sefaria:` and a topic, or `claude` for 37 authors whose years are AI estimates: Claude, an AI model, gave them from general knowledge and checked no source |
| `books.tsv` | Volumes that are the same book by the same author as one on Sefaria. They use Sefaria's date |
| `charts.json` | Made by `build.py`. `dicta`: for each volume its corpus (a number in `corpora`), earliest year, latest year and words. `words`: how many words each other source has from each year. `authors`: words of each Ben-Yehuda author. `ai`: titles of the 81 volumes placed by a `claude` row, which the site marks “AI estimate” |

A volume without a date of its own is placed in its author's adult years: from 25 until death, and never after the year this copy was printed. Of 1,067 volumes, 849 have a date. The others count in the corpus charts and stay off the time charts. Claude matched authors by name and checked them against the year of printing, so a namesake can still have slipped through. No scholar has checked the matches or the years. To correct one, edit its row in `authors.tsv` and put where the new years come from in `source`, or delete the row to leave the author undated, and build again.

Dicta's own subject labels decide the corpus. Where Sefaria has the same corpus, its name is used.

## Building

`python3 build.py <folder of built sources> <Dicta's books.json>`

The first is what `one-search/build/build.py` writes. Build again when a source there changes.
