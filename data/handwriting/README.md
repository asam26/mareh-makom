# Words in real handwriting

Lines cut from photos of 17 dated Hebrew manuscripts at the British Library and letters and contracts from the Cairo Geniza at the University of Pennsylvania, for the card "Your word in real handwriting".

- `l/<n>.jpg`: one line of writing, straightened. All photos are marked public domain by the libraries and come through OPenn (https://openn.library.upenn.edu/, collections 0047 and 0002).
- `list.json`: `m` the manuscripts (date `d`, sort year `y`, what it is `s`, shelfmark `p`, credit `c`, link `u`), `l` the lines: [manuscript, page number on OPenn, folio, place in the text, width, height, paper color], `n` [pages read, words and forms covered].
- `w/<n>.json`: one file for each first letter, in the order אבגדהוזחטיכלמנסעפצקרשת: word -> [[line, left, width], ...] in thousandths of the line's width.

## How the words were found
Kraken (https://kraken.re) read the pages with its model for medieval Hebrew bookhands, BiblIA_01 (Daniel Stökl Ben Ezra, https://zenodo.org/records/5468286, CC BY-SA 4.0; the model is not in this repository). Each line was then placed in the known text (Tanakh, Rashi on the Torah, Genesis Rabbah, Mishnah) or, for the Geniza, in the transcription at the Princeton Geniza Project. A word is kept only where the program and the text agree on every letter. Letters that an editor filled in do not count. Nine Geniza words (ישראל and אברהם) were found by eye by Claude, an AI model.

In lines that could be placed, the program read about 95 of 100 letters as the text has them in square Bible hands, 75 to 85 in half-cursive hands and in the neatest Geniza letters, and too few to use in quick Geniza hands.

Claude looked at some 300 words by eye and found all of them right. No scholar has checked them. Kraken only reads what is on the page; the texts it is compared with are scholars' editions. Dates and places are the libraries' own.
