#!/bin/bash
# The whole index from nothing: bash index.sh SOURCES OUT SITE SITE2 ADDRESS2 (SITE2 holds what doesn't fit on SITE, ADDRESS2 is where it will be; about 30 minutes, 4 processors, 16 GB of memory)
set -euo pipefail
cd "$(dirname "$0")"
python3 fetch.py "$1" index
mkdir -p "$2"
for s in sefaria scrolls geniza midrash benyehuda inscriptions english englishnc dicta; do python3 build.py "$1" "$2/$s" $s | tail -4; done
python3 links.py "$1" "$2"
python3 forms.py "$2"
node check.js "$2"
python3 site.py "$2" "$3" "$4" "$5"
