#!/usr/bin/env python3
"""art.py MI1.DAT - the blitter's Monkey Island test (miblit.asm): takes the SCUMM Bar (room 28) and
three costumes from the owner's own copy of the SAM port's MI1.DAT and writes, in build/ (never
committed: it is the game's art):
  art.bin   what the program copies into the board's memory: the room (640 x 144, SAM mode 4, 320
            bytes a row) and the actors' frames (rows of bytes, see-through pixels as colour T)
  data.asm  the font, the room's palette, the frame table and the Z80's fix-ups
The SAM port draws 4-bit pixels, two to a byte, and the blitter's see-through copy works on whole bytes:
a byte with one see-through pixel is copied with T in it and then put right by the Z80 (a fix-up:
the screen byte AND mask OR value)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, HERE)
import fonts  # noqa: E402
from mi4s import room, costume_blob, actor_frames  # noqa: E402

ROOM = 28                         # the SCUMM Bar
ACTORS = [1, 32, 54]              # Guybrush, two pirates
T = 10                            # a colour no frame uses: see-through
KEY = T * 17
OUT = os.path.join(HERE, 'build')

d = open(sys.argv[1], 'rb').read()
r = room(d, ROOM)
assert (r['w'], r['h']) == (640, 144)
art = bytearray(r['img'])         # board offset 0: the room

frames = []                       # (actor, dir, n) -> entry
fixups = []
for a, cid in enumerate(ACTORS):
    walk, stand = actor_frames(costume_blob(d, cid), r['cmap'])
    for direction in (0, 1):      # 0 right, 1 left (mirrored)
        for n, (px, ox, oy) in enumerate([stand] + walk):
            if direction:
                w = len(px[0])
                px = [row[::-1] for row in px]
                ox = w - 1 - ox + 1     # the feet stay at the same place
            if ox & 1:                  # the left edge on an even pixel
                px = [[-1] + row for row in px]
                ox += 1
            if len(px[0]) & 1:
                px = [row + [-1] for row in px]
            wb, h = len(px[0]) // 2, len(px)
            off = len(art)
            fx = []
            for y, row in enumerate(px):
                for b in range(wb):
                    hi, lo = row[2 * b], row[2 * b + 1]
                    art.append(((hi if hi >= 0 else T) << 4) | (lo if lo >= 0 else T))
                    if (hi < 0) != (lo < 0):    # one see-through: a fix-up
                        # one byte: bit 7 set = keep the screen's left pixel and put this in the right
                        fx.append((y, b, 0x80 | lo if hi < 0 else hi))
            frames.append(dict(off=off, wb=wb, h=h, oxb=ox // 2, oy=oy, fx=len(fixups), nfx=len(fx)))
            fixups.extend(fx)
ART_PAGES = -(-len(art) // 16384)
art += bytes(ART_PAGES * 16384 - len(art))
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'art.bin'), 'wb').write(art)

font = fonts.font6()
out = ['; made by art.py from MI1.DAT: do not edit, do not commit']
def table(label, data):
    out.append('%s:' % label)
    for i in range(0, len(data), 16):
        out.append('        defb ' + ','.join(str(b) for b in data[i:i + 16]))
fnt = []
for c in range(32, 128):
    for row in font[c]:
        px = [(row >> (5 - x)) & 1 if x < 6 else 0 for x in range(8)]
        for b in range(4):
            fnt.append((0xF0 if px[2 * b] else 0) | (0x0F if px[2 * b + 1] else 0))
table('font', fnt)
table('room_clut', r['pal'])
out.append('ART_PAGES: equ %d' % ART_PAGES)
out.append('KEY: equ %d' % KEY)
out.append('NFR: equ %d          ; frames an actor (stand + walk) a direction' % (len(frames) // len(ACTORS) // 2))
out.append('; each frame: SRC in the board (3 bytes, from BIMG), bytes a row, rows, feet x (bytes), feet y, fix-ups (address, count)')
out.append('frame_tab:')
for f in frames:
    o = f['off']
    out.append('        defb %d,%d,%d,%d,%d,%d,%d' % (o & 255, (o >> 8) & 255, o >> 16, f['wb'], f['h'], f['oxb'], f['oy']))
    out.append('        defw fix_tab+%d' % (3 * f['fx']))
    out.append('        defb %d' % f['nfx'])
out.append('fix_tab:')
for y, b, v in fixups:
    out.append('        defb %d,%d,%d' % (y, b, v))
open(os.path.join(OUT, 'data.asm'), 'w').write('\n'.join(out) + '\n')
print('art.bin %d bytes (%d pages), %d frames, %d fix-ups; palette %s' % (len(art), ART_PAGES, len(frames), len(fixups), r['pal'].hex()))
