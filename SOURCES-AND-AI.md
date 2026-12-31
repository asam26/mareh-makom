# Who made what

This records which parts of Mareh Makom come from people and their published work, which come from software, and which were made by AI. "AI" here means Claude, an AI model made by Anthropic, unless another program is named.

**No scholar has checked anything listed under "Made by AI", and no person's review has been recorded yet.** Andrew chose and approved these features, which is not the same as reviewing each fact.

## Reviewed or not

The site shows two levels, as [Sefaria does](https://www.sefaria.org/ai):

| Mark | Meaning |
|---|---|
| Outlined, "not reviewed" (short marks such as "AI estimate" are outlined too) | No person has reviewed it |
| Filled, "reviewed" | A person read all of it and corrected what they found. The label says who and when |

Claim a review only when the person has said they did it, and record who, when and what they read. "Reviewed by the site's creator" is right for Andrew; "checked by a scholar" is only for a scholar. A review ends when the text changes. Word pages handle this themselves: see `words/build/README.md`. Elsewhere, add the class `rv` to the mark, say who and when beside it, and note it in the table below.

## The words we use

| Label | Meaning |
|---|---|
| Written by AI | Claude wrote the text or the rules, sometimes from published sources |
| AI estimate (Claude), from general knowledge | Claude gave a date or place and checked no source |
| AI choice (Claude), based on … | Claude read the source named and chose from it. The facts are the source's, the choice is AI's |
| Corrected by AI | People wrote the text; Claude fixed errors from scanning |
| Calculated from … | A fixed rule applied to someone else's data, with no judgment about the case at hand |
| Found by software, read by computer | A program matched or read texts that people wrote. It can mismatch or misread |

On the site, a small outlined mark ("Written by AI", "AI estimate" and so on) shows the first four. It opens the About page at `#ai`.

## Made by AI

| What | Where | What Claude did, and from what | Marked on the site |
|---|---|---|---|
| The story of each letter | `LS_L` in `index.html` | Wrote the stories from the table of signs in Wikipedia's "Proto-Sinaitic script" and general knowledge. "Widely agreed", "likely" and "debated" are its own judgment | On the card and in exports |
| How it was pronounced | `PS` in `index.html` | Wrote the rules from Khan (2020) for Tiberian, the Encyclopaedia Judaica and Wikipedia for the others. Modern Hebrew rests on Wikipedia alone | On the card and in exports |
| Captions and dates of old scripts | `SC_L`, `SC_G` in `index.html` | Wrote them from the type designers' notes and published sources. Changes are listed in `data/scripts/README.md` | On the card and in exports |
| Captions of pictures | `data/diagrams/list.json`; `DG_W`, `DG_L`, `IL_P` in `index.html` | Wrote captions from the pictures and library records, and matched pictures and Ilanot Project pages to words | On the card, in the larger view and in exports |
| Captions of manuscript pages | `data/manuscript-pages/list.json` | Chose the pages and wrote captions from library records | In the passage viewer |
| Word pages | `words/build/data/` | Wrote meanings, findings and notes. The numbers come from Sefaria's search | At the top of each page, with whether a person has reviewed it |
| Years of 37 Dicta authors | rows marked `claude` in `data/dates/authors.tsv` | Estimated from general knowledge. 81 volumes by 36 of them are dated this way (`ai` in `charts.json`) | "AI estimate" in two charts and their CSV files, and in "How the other sources are dated" |
| Estimated places and dates | `data/estimates/` | Some estimates, some choices based on Sefaria, some calculated. Each value says which in `data/estimates.json` | Only the Time period and Place filter uses them, never the charts. "AI-estimated" beside a passage and in a book's details, and in the notes under the count, where they can be left out |
| Openings from The Jewish Encyclopedia | `data/encyclopedia/` | Corrected scanning errors, shortened the text and matched it to search words. People wrote the articles in 1901–1906 | On the card |
| Books with uncertain dates | `UNS` in `index.html` | Chose the books and summed up the usual dates from the reference works linked in `UNS_SRC` | Under the timeline. The answers given to AI assistants (`mcp/`) don't say so yet |
| Matching Dicta authors to Wikidata and Sefaria | `data/dates/authors.tsv`, `books.tsv` | Matched by name and checked against years of printing. The years are Wikidata's or Sefaria's | No, only here |
| Map positions and regions | `GAZ`, `REG` in `index.html` | Typed in coordinates of towns and drew the borders of regions. The source of the coordinates wasn't recorded | No, only here |
| Sample answer in "Check an AI answer" | `CK_EX` in `index.html` | Wrote it, with mistakes on purpose, to show how the check works | Offered as an example, not as a source |

Claude also drafted the site's explanations and wrote its code.

### Checks made by AI, not by scholars

| Check | Result |
|---|---|
| Words matched to their English translations (`data/renderings/`) | 80 looked at, about 9 in 10 right |
| Geniza pages matched to passages | 148 looked at, 146 right, 2 parallel passages |
| Words in real handwriting | About 300 looked at, none wrong |
| Openings of manuscript pages | Each compared with its page |

## Made by software

| What | Where | Program |
|---|---|---|
| Hebrew words matched to their translations | `data/renderings/` | eflomal, a statistical word aligner |
| Hebrew behind English words | `data/originals/` | Software that compared Sefaria's translations with their originals |
| Hebrew behind German, French, Polish and Esperanto words | `data/originals/de`, `fr`, `pl`, `eo` | The same, by software Claude wrote. Claude read random samples and corrected about ten words; no person has checked them |
| Words found in photos of manuscripts | `data/handwriting/` | Kraken, with the BiblIA model by Daniel Stökl Ben Ezra. Kept only where it agrees with the known text |
| When each word is said in Rabbi Be'eri's recordings | `data/hear/` | ivrit-ai's Hebrew Whisper, a speech recognition model. The voices are people's |
| Text of the Dicta library | Search index | Read from scans by Dicta |
| Computer-read Geniza pages | `data/geniza/`, search index | Read from photos by the MiDRASH project |
| "Quotations found by software" | Sefaria's links | Sefaria's own matching |
| Counts, rankings, groups and "What stands out" | `index.html`, `data/norms.json`, `rates-*.json`, `common.json`, `gematria/`, `links/`, `map/map.json` | Calculated by fixed rules |

## Made by people

Texts, translations, dictionaries, topics, dates and places recorded by Sefaria (`data/catalog.json`, `places.json`, `topics.json`); the dictionary word of each word in Tanakh, from the Open Scriptures Hebrew Bible and MACULA Hebrew (`data/bible-words/`, `vowels/`); the scrolls as transcribed by Martin Abegg and colleagues (`data/scrolls/`); transcriptions and descriptions by the Princeton Geniza Project (`data/geniza/`); the inscriptions, from Brown University; Project Ben-Yehuda; the Jewish English Lexicon (`data/jel/`); questions on Mi Yodeya; Hebcal's calendar (`data/readings.json`); the recordings; letter shapes (`data/scripts/`); and the names, dates and credits of manuscripts, from their libraries. Some of these projects use software of their own; see each source.

## Adding something new

If AI writes, estimates, chooses or corrects anything, add a row here, mark the data itself (a `source` or `by` field), and put the mark on the site beside it. Don't write "checked", "by hand" or "by eye" without saying who did it.
