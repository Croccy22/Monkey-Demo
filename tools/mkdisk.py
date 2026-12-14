#!/usr/bin/env python3
"""mkdisk.py - build/monkey.mgt: one CODE file, "AUTOmonkey" (loads at 81920, page 4, and runs itself, so
the disk boots straight into it): the program padded to 32K (pages 4-5), the art (build/art.bin, from
page 6), then 256K of music (16 pages), left as zeros here. Only one copy: it won't fit twice.

The music is filled in on the board's web page from the owner's MUSIC.SND, so none of it passes through
here. build/music_map.json says where it goes: "runs", [image offset, bytes] in the order of the music's
bytes (each run is part of one 510-byte sector of the file)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import snap128  # noqa: E402

B = os.path.join(HERE, 'build')
MUSIC = 256 * 1024
prog = open(os.path.join(B, 'miblit.bin'), 'rb').read()
if len(prog) > 0x6000:
    raise SystemExit('the program is %d bytes: it must end below 6000 (its buffer)' % len(prog))
art = open(os.path.join(B, 'art.bin'), 'rb').read()
assert len(art) % 16384 == 0
data = prog + bytes(0x8000 - len(prog)) + art + bytes(MUSIC)
mus0 = 0x8000 + len(art)                  # the music's offset in the file's data

d = snap128.MgtImage()
first = d.used
d.add_code('AUTOmonkey', data, 4, 0, 5, 0)

# where each part of the music went: the file is the 9-byte header and the data, 510 bytes a sector,
# from track 4 side 0 on (as add_code writes it)
SPT = snap128.SPT
runs = []
s, end = 9 + mus0, 9 + mus0 + MUSIC
while s < end:
    k = first + s // 510
    track, side, sector = (4 + k // SPT) % 80, (4 + k // SPT) // 80, k % SPT + 1
    n = min(510 - s % 510, end - s)
    runs.append([snap128.dsk_at(track, side, sector) + s % 510, n])
    s += n
assert sum(n for _, n in runs) == MUSIC
for off, n in runs:                       # still zeros there
    assert not any(d.image[off:off + n])

open(os.path.join(B, 'monkey.mgt'), 'wb').write(d.image)
json.dump(dict(bytes=MUSIC, runs=runs), open(os.path.join(B, 'music_map.json'), 'w'), separators=(',', ':'))
print('monkey.mgt: "AUTOmonkey" CODE 81920,%d (program %d bytes, art %dK, music %dK in %d runs)'
      % (len(data), len(prog), len(art) // 1024, MUSIC // 1024, len(runs)))
