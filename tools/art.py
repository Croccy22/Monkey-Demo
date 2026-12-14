#!/usr/bin/env python3
"""art.py MI1.DAT [--preview DIR] - the blitter's Monkey Island test (miblit.asm): the SCUMM Bar (room 28)
as the game shows it, from the owner's own copy of the SAM port's MI1.DAT. Writes, in build/ (never
committed: it is the game's art):
  art.bin   what the program copies into the board's memory, from page BIMG:
            - the room, 144 rows of 512 bytes (320 used: 640 pixels, SAM mode 4), with the animated
              objects in their first pictures (5 pages, so a row never crosses a page);
            - each animated object's pictures as patches: the clean room with that picture on it, w / 2
              bytes x h rows, none crossing a page (the Z80 copies them into the room as they change);
            - the actors' frames (rows of bytes, see-through pixels as the frame's own KEY colour);
            - the pieces of the room in front of the actors (the z-plane: the tables and the post), the
              other pixels as the piece's KEY colour.
  data.asm  the font, the palette and the tables for all of these
--preview DIR saves pictures of the room, the objects' pictures and the actors."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fonts  # noqa: E402
import mi4s  # noqa: E402

ROOM = 28                         # the SCUMM Bar
PAGE = 16384
ROWB = 512                        # the room's bytes a row in the board's memory
OUT = os.path.join(HERE, 'build')

# the animated objects (room 28's local scripts 200-210), in the order the program uses them
CANDLE = [325, 326, 327]                          # 200: a random one every game tick
CHAND = [335, 336, 337, 338, 339, 340]            # 206: the pirate swinging on the chandelier
CHAIN = [370, 371, 372]                           # 206: its chain
FLIP = [369, 368]                                 # 207: 369 for 1 s, 368 for 2 s
GROUPS = [341, 344, 347, 350, 353, 356, 359, 362, 365]   # 208-210: the pirates at the tables, 3 pictures each
STILL = [373, 374, 375, 376, 377]                 # one picture each (the mugs): part of the room
ANIM = CANDLE + CHAND + CHAIN + FLIP + [g + i for g in GROUPS for i in range(3)]
# the slots (one picture showing in each): candle, chandelier, chain, 368/369, the groups, the stills
SLOTS = [CANDLE, CHAND, CHAIN, FLIP] + [[g, g + 1, g + 2] for g in GROUPS] + [[m] for m in STILL]
PICS = ANIM + STILL                                # every picture: patch_tab, objfg_tab in this order
# the walk boxes' masks (room 28: x43-330 by the tables 1, the middle and right 0): routes through them
GB_ROUTE = [(50, 130), (98, 133), (121, 133), (150, 135), (330, 135), (348, 138), (367, 140), (466, 140),
            (530, 134), (600, 130)]
CK_ROUTE = [(630, 121), (595, 125), (540, 131), (480, 137)]   # from the kitchen door out (scripts 215-216)
GB_SPEED, CK_SPEED = 1.25, 0.75                    # pixels a frame

# the actors: (name, costume, walk anim, stand anim, limbs (None = all))
GUYBRUSH = (1, 9, 5)
COOK = (26, 9, 5)
BOSSES = 24                        # actor 3, "important-looking pirates": anim 6, limbs 0-2, at 440, 132
BOSS_ANIM, BOSS_X, BOSS_Y = 6, 440, 132


def main():
    args = sys.argv[1:]
    prev = None
    if '--preview' in args:
        i = args.index('--preview')
        prev = args[i + 1]
        del args[i:i + 2]
    d = open(args[0], 'rb').read()
    r = mi4s.room(d, ROOM)
    assert (r['w'], r['h']) == (640, 144)
    ro = mi4s.room_objects(d, ROOM)
    objs = {o['id']: o for o in ro['objs']}
    cmap = r['cmap']

    # the room as pixels (clean), then with the first pictures on it
    W, H = 640, 144
    clean = [[(r['img'][y * 320 + x // 2] >> (0 if x & 1 else 4)) & 15 for x in range(W)] for y in range(H)]

    def put(px, oid):
        o = objs[oid]
        for y in range(o['h']):                   # an object's picture is a whole rectangle (its "mask" is
            for x in range(o['w']):               # its own z-plane: which pixels stand in front of actors)
                px[o['y'] + y][o['x'] + x] = o['img'][y][x]

    # no two animated objects (or the still ones) share a pixel, so each patch is the clean room + one picture
    cover = {}
    # (the still ones may overlap them: SCUMM draws the lower table entries last, so they go on top)
    for oid in ANIM:
        o = objs[oid]
        assert o['img'] and o['x'] % 2 == 0 and o['w'] % 2 == 0
        slot = next((g for g in GROUPS if g <= oid < g + 3), None) or \
            next((tuple(s) for s in (CANDLE, CHAND, CHAIN, FLIP) if oid in s), oid)
        for y in range(o['h']):
            for x in range(o['w']):
                if True:
                    p = (o['x'] + x, o['y'] + y)
                    assert cover.get(p, slot) == slot, 'objects %s and %s overlap' % (cover[p], slot)
                    cover[p] = slot
    room = [row[:] for row in clean]
    for oid in [CANDLE[0], CHAND[0], CHAIN[0], FLIP[0]] + GROUPS + STILL:
        put(room, oid)

    def to_bytes(px, x0, y0, w, h):
        return bytes(((px[y0 + y][x0 + x] << 4) | px[y0 + y][x0 + x + 1]) for y in range(h) for x in range(0, w, 2))

    art = bytearray()
    for y in range(H):
        art += to_bytes(room, 0, y, W, 1) + bytes(ROWB - 320)
    art += bytes(5 * PAGE - len(art))

    # the patches: none crossing a page
    patches = []
    for oid in PICS:
        o = objs[oid]
        px = [row[:] for row in clean]
        put(px, oid)
        for still in STILL:
            put(px, still)
        b = to_bytes(px, o['x'], o['y'], o['w'], o['h'])
        if len(art) // PAGE != (len(art) + len(b) - 1) // PAGE:
            art += bytes(PAGE - len(art) % PAGE)
        patches.append(dict(id=oid, off=len(art), xb=o['x'] // 2, y=o['y'], wb=o['w'] // 2, h=o['h']))
        art += b

    # the actors' frames: an even left edge, see-through as a colour the frame doesn't use
    frames = []

    def add_frame(px, ox, oy, mirror=False):
        if mirror:
            w = len(px[0])
            px = [row[::-1] for row in px]
            ox = w - 1 - ox + 1
        if ox & 1:
            px = [[-1] + row for row in px]
            ox += 1
        if len(px[0]) & 1:
            px = [row + [-1] for row in px]
        used = set(v for row in px for v in row if v >= 0)
        key = next(k for k in (10, 15, 14, 13, 12, 11, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0) if k not in used)
        wb, h = len(px[0]) // 2, len(px)
        off = len(art)
        for row in px:
            for b in range(wb):
                hi, lo = row[2 * b], row[2 * b + 1]
                art.append(((hi if hi >= 0 else key) << 4) | (lo if lo >= 0 else key))
        frames.append(dict(off=off, wb=wb, h=h, oxb=ox // 2, oy=oy, key=key * 17, px=px))
        return len(frames) - 1

    def walker(cid, walk, stand):
        c = mi4s.costume_blob(d, cid)
        wk, st = mi4s.actor_frames(c, cmap, walk, stand)
        first = len(frames)
        for mirror in (False, True):          # right, then left
            for px, ox, oy in [st] + wk:
                add_frame(px, ox, oy, mirror)
        return first, 1 + len(wk)

    gb_first, gb_n = walker(*GUYBRUSH)
    ck_first, ck_n = walker(*COOK)

    # the important-looking pirates: each of the three (limbs 0-2) its own sprite and picture sequence
    c = mi4s.costume_blob(d, BOSSES)
    info = mi4s.costume(c)
    an = mi4s.anim(c, info, BOSS_ANIM)
    bosses = []
    for limb in (0, 1, 2):
        seq, last, made = [], None, {}
        for cmd in an[limb]:
            if cmd < 0x79:
                last = cmd
            if last is None:
                continue
            if last not in made:
                px, ox, oy = mi4s.compose(c, info, {limb: last}, cmap)
                made[last] = add_frame(px, ox, oy)
            seq.append(made[last])
        bosses.append(seq)

    # the pieces in front of the actors: the z-plane's shapes (8-connected), whole bytes
    z = [[(ro['z'][y * ro['zw'] + x // 8] >> (7 - x % 8)) & 1 for x in range(W)] for y in range(H)]
    for oid in PICS:                               # an object's own z-plane replaces the room's under it
        o = objs[oid]
        for y in range(o['y'], o['y'] + o['h']):
            for x in range(o['x'], o['x'] + o['w']):
                z[y][x] = 0
    seen = [[0] * W for _ in range(H)]
    pieces = []
    for y in range(H):
        for x in range(W):
            if z[y][x] and not seen[y][x]:
                st, pts = [(x, y)], []
                seen[y][x] = 1
                while st:
                    a, b = st.pop()
                    pts.append((a, b))
                    for da in (-1, 0, 1):
                        for db in (-1, 0, 1):
                            p, q = a + da, b + db
                            if 0 <= p < W and 0 <= q < H and z[q][p] and not seen[q][p]:
                                seen[q][p] = 1
                                st.append((p, q))
                if len(pts) < 8:
                    continue
                x0 = min(p for p, _ in pts) & ~1
                x1 = (max(p for p, _ in pts) + 2) & ~1
                y0, y1 = min(q for _, q in pts), max(q for _, q in pts) + 1
                inside = set(pts)
                used = set(room[q][p] for p, q in pts)
                key = next(k for k in range(15, -1, -1) if k not in used)
                off = len(art)
                for q in range(y0, y1):
                    for p in range(x0, x1, 2):
                        hi = room[q][p] if (p, q) in inside else key
                        lo = room[q][p + 1] if (p + 1, q) in inside else key
                        art.append(hi << 4 | lo)
                pieces.append(dict(off=off, xb=x0 // 2, y=y0, wb=(x1 - x0) // 2, h=y1 - y0, key=key * 17))

    # each picture's own z-plane (its pixels in front of the actors), as it shows (the stills on top)
    objfg = []
    for oid in PICS:
        o = objs[oid]
        px = [row[:] for row in clean]
        put(px, oid)
        for still in STILL:
            put(px, still)
        on = [(x, y) for y in range(o['h']) for x in range(o['w']) if o['mask'][y][x]]
        if not on:
            objfg.append(None)
            continue
        x0 = min(x for x, _ in on) & ~1
        x1 = (max(x for x, _ in on) + 2) & ~1
        y0, y1 = min(y for _, y in on), max(y for _, y in on) + 1
        used = set(px[o['y'] + y][o['x'] + x] for x, y in on)
        key = next(k for k in range(15, -1, -1) if k not in used)
        off = len(art)
        for y in range(y0, y1):
            for x in range(x0, x1, 2):
                hi = px[o['y'] + y][o['x'] + x] if o['mask'][y][x] else key
                lo = px[o['y'] + y][o['x'] + x + 1] if o['mask'][y][x + 1] else key
                art.append(hi << 4 | lo)
        objfg.append(dict(off=off, xb=(o['x'] + x0) // 2, y=o['y'] + y0, wb=(x1 - x0) // 2, h=y1 - y0, key=key * 17))

    # the walk boxes (resource word 1: a count, then 20 bytes each: 4 corners (x, y words: ul, ur, lr, ll),
    # the mask, ...); a route is followed a step a frame, each step with its box's mask
    R = mi4s.room_resource(d, ROOM)
    bo = R[2] | R[3] << 8
    boxes = []
    for i in range(R[bo]):
        e = R[bo + 1 + 20 * i:bo + 21 + 20 * i]
        c = [e[2 * k] | e[2 * k + 1] << 8 for k in range(8)]
        boxes.append(dict(ul=(c[0], c[1]), ur=(c[2], c[3]), lr=(c[4], c[5]), ll=(c[6], c[7]), mask=e[16]))

    def box_mask(x, y):
        best = None
        for b in boxes:
            ys = [b['ul'][1], b['ur'][1], b['lr'][1], b['ll'][1]]
            xs = [b['ul'][0], b['ur'][0], b['lr'][0], b['ll'][0]]
            if min(ys) - 1 <= y <= max(ys) + 1 and min(xs) - 1 <= x <= max(xs) + 1:
                return b['mask']
            dd = (x - sum(xs) / 4) ** 2 + (y - sum(ys) / 4) ** 2
            if best is None or dd < best[0]:
                best = (dd, b['mask'])
        return best[1]

    def path(route, speed):
        pts = []
        for (ax, ay), (bx, by) in zip(route, route[1:]):
            n = max(1, int(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 / speed))
            for k in range(n):
                x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                pts.append((round(x * 4), round(y), 1 if bx < ax else 0, box_mask(x, y)))
        x, y = route[-1]
        pts.append((x * 4, y, pts[-1][2], box_mask(x, y)))
        return pts
    gb_path = path(GB_ROUTE, GB_SPEED)
    ck_path = path(CK_ROUTE, CK_SPEED)

    art_pages = -(-len(art) // PAGE)
    art += bytes(art_pages * PAGE - len(art))
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, 'art.bin'), 'wb').write(art)

    # data.asm
    out = ['; made by art.py from MI1.DAT: do not edit, do not commit']

    def table(label, data):
        out.append('%s:' % label)
        for i in range(0, len(data), 16):
            out.append('        defb ' + ','.join(str(b) for b in data[i:i + 16]))
    font = fonts.font6()
    fnt = []
    for ch in range(32, 128):
        for row in font[ch]:
            px = [(row >> (5 - x)) & 1 if x < 6 else 0 for x in range(8)]
            for b in range(4):
                fnt.append((0xF0 if px[2 * b] else 0) | (0x0F if px[2 * b + 1] else 0))
    table('font', fnt)
    table('room_clut', r['pal'])
    out.append('ART_PAGES: equ %d' % art_pages)
    out.append('GB_FIRST: equ %d' % gb_first)
    out.append('GB_NFR: equ %d' % gb_n)
    out.append('CK_FIRST: equ %d' % ck_first)
    out.append('CK_NFR: equ %d' % ck_n)
    out.append('BOSS_X: equ %d' % BOSS_X)
    out.append('BOSS_Y: equ %d' % BOSS_Y)
    out.append('NPIECES: equ %d' % len(pieces))
    out.append('; each frame (8 bytes): SRC in the board from BIMG (3), bytes a row, rows, feet x (bytes), feet y, KEY')
    out.append('frame_tab:')
    for f in frames:
        o = f['off']
        out.append('        defb %d,%d,%d,%d,%d,%d,%d,%d' % (o & 255, (o >> 8) & 255, o >> 16, f['wb'], f['h'], f['oxb'], f['oy'], f['key']))
    for i, seq in enumerate(bosses):
        table('boss_seq%d' % i, seq + [255])
    out.append('; each patch (8 bytes): its page (from BIMG), offset in it (2), the room x byte (2), y, bytes a row, rows')
    out.append('patch_tab:')
    for p in patches:
        out.append('        defb %d,%d,%d,%d,%d,%d,%d,%d   ; object %d' % (p['off'] // PAGE, p['off'] % PAGE & 255, p['off'] % PAGE >> 8,
                                                                       p['xb'] & 255, p['xb'] >> 8, p['y'], p['wb'], p['h'], p['id']))
    names = [('P_CANDLE', CANDLE), ('P_CHAND', CHAND), ('P_CHAIN', CHAIN), ('P_FLIP', FLIP), ('P_GROUPS', [GROUPS[0]])]
    for name, lst in names:
        out.append('%s: equ %d' % (name, ANIM.index(lst[0])))
    out.append('NGROUPS: equ %d' % len(GROUPS))
    out.append('P_STILL: equ %d' % len(ANIM))
    out.append('NSLOTS: equ %d' % len(SLOTS))
    out.append('; each picture: the slot it shows in; then each slot: the picture it shows at first')
    table('patch_slot', [next(k for k, sl in enumerate(SLOTS) if oid in sl) for oid in PICS])
    table('slot_init', [PICS.index(sl[0]) for sl in SLOTS])
    out.append('; each picture\'s own z-plane (9 bytes, as piece_tab; bytes a row 0: none)')
    out.append('objfg_tab:')
    for f in objfg:
        if f is None:
            out.append('        defb 0,0,0,0,0,0,0,0,0')
        else:
            o = f['off']
            out.append('        defb %d,%d,%d,%d,%d,%d,%d,%d,%d' % (o & 255, (o >> 8) & 255, o >> 16, f['xb'] & 255, f['xb'] >> 8, f['y'], f['wb'], f['h'], f['key']))
    for name, pts in (('gb', gb_path), ('ck', ck_path)):
        out.append('%s_PLEN: equ %d' % (name.upper(), len(pts)))
        out.append('; %s\'s route: x (quarter pixels, 2), y, bit 0 heading left (going forwards), bit 1 behind the z-plane' % name)
        out.append('path_%s:' % name)
        for i in range(0, len(pts), 4):
            out.append('        defb ' + ','.join('%d,%d,%d,%d' % (x & 255, x >> 8, y, lft | m << 1) for x, y, lft, m in pts[i:i + 4]))
    out.append('; each piece in front of the actors (9 bytes): SRC from BIMG (3), the room x byte (2), y, bytes a row, rows, KEY')
    out.append('piece_tab:')
    for p in pieces:
        o = p['off']
        out.append('        defb %d,%d,%d,%d,%d,%d,%d,%d,%d' % (o & 255, (o >> 8) & 255, o >> 16, p['xb'] & 255, p['xb'] >> 8, p['y'], p['wb'], p['h'], p['key']))
    open(os.path.join(OUT, 'data.asm'), 'w').write('\n'.join(out) + '\n')
    print('art.bin %d bytes (%d pages): room, %d patches, %d frames (Guybrush %d, cook %d, bosses %s), %d pieces in front, '
          '%d pictures with their own; routes %d and %d steps, behind at %d and %d'
          % (len(art), art_pages, len(patches), len(frames), 2 * gb_n, 2 * ck_n, [len(set(s)) for s in bosses], len(pieces),
             sum(1 for f in objfg if f), len(gb_path), len(ck_path), sum(p[3] for p in gb_path), sum(p[3] for p in ck_path)))

    if prev:
        from PIL import Image
        os.makedirs(prev, exist_ok=True)

        def rgb(p):
            lv = lambda hi, lo: ((hi * 2 + lo) * 2 + ((p >> 3) & 1)) * 255 // 7
            return (lv((p >> 5) & 1, (p >> 1) & 1), lv((p >> 6) & 1, (p >> 2) & 1), lv((p >> 4) & 1, p & 1))
        pal = [rgb(v) for v in r['pal']]
        im = Image.new('RGB', (W, H))
        q = im.load()
        scene = [row[:] for row in room]

        def sprite(fi, fx, fy):
            f = frames[fi]
            for y, row in enumerate(f['px']):
                for x, v in enumerate(row):
                    X, Y = fx - f['oxb'] * 2 + x, fy - f['oy'] + y
                    if v >= 0 and 0 <= X < W and 0 <= Y < H:
                        scene[Y][X] = v
        for i in range(3):
            sprite(bosses[i][0], BOSS_X, BOSS_Y)
        sprite(gb_first + 2, 300, 136)
        sprite(ck_first + ck_n + 2, 560, 125)
        for p in pieces:                           # in front of the cook
            for y in range(p['h']):
                for x in range(p['wb'] * 2):
                    X, Y = p['xb'] * 2 + x, p['y'] + y
                    if z[Y][X]:
                        scene[Y][X] = room[Y][X]
        for y in range(H):
            for x in range(W):
                q[x, y] = pal[scene[y][x]]
        im.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(prev, 'scene.png'))


if __name__ == '__main__':
    main()
