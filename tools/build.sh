#!/bin/sh
# build.sh MI1.DAT - the art from the owner's MI1.DAT, then the demo (pip install pyz80). Output in build/.
set -e
cd "$(dirname "$0")"
python3 art.py "$1"
pyz80 --nozip -o build/miblit.dsk --obj=build/miblit.bin --mapfile=build/miblit.map miblit.asm
ls -l build/miblit.bin
