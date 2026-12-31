# Word pages

`data/<word>.json` holds one page each. Claude, an AI model, wrote the text (`gloss`, `title`, `description`, `intro`, `found`, `centNote`, and the notes in `phrases` and `taught`), and no scholar has checked it. The numbers come from Sefaria's search. The pages say so at the top.

## Recording a review

Each page says "Written by AI, not reviewed" until a person has read all of its text and said so. Then run

`node words/build/build.mjs --reviewed chesed 2027-01-02`

This adds `review` to the page's data file: `by` (who), `date`, and `text`, a fingerprint of the words they read (every field in the file, new ones included). The page then says "Written by AI, reviewed", by whom and when. If the text changes later, the fingerprint no longer matches and the page goes back to "not reviewed", with a warning from the build. New passage counts alone don't end a review, but numbers inside sentences do.

`by` is "the site’s creator" unless given as a last argument, such as `"Prof. Jane Doe, Hebrew University"`. Never write "checked by a scholar" for the site's creator. Record a review only when the person has said they did it; approving a page's design isn't a review.

`node build.mjs` makes the pages.
