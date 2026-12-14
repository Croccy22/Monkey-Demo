#!/usr/bin/env python3
"""test_miblit.py - runs miblit in Sam-FPGA's model of the SAM and the blitter (tools/scrolldemo/
test_scrolldemo.py: a Z80 from the `z80` package, the paging, the board's memory, the frame interrupt,
the blitter's jobs), with the blitter's version 4 see-through by nibble added, and the frame interrupt
held low for 384 T (longer than the handler, as on the SAM).

Checks: the art reaches the board's memory; the screens flip; the camera follows Guybrush; frames a second;
the frame counter counts each interrupt once; SAMantha is set up; SPACE goes back to BASIC. With --png DIR
it saves the shown screen now and then (needs the game's art: build/ from build.sh).

    pip install z80 pillow numpy;  SAMFPGA=path/to/Sam-FPGA python3 test_miblit.py [--version 2|5] [--png DIR]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SF = os.environ.get('SAMFPGA', os.path.join(HERE, '..', '..', 'sam-fpga'))
sys.path.insert(0, os.path.join(SF, 'tools', 'scrolldemo'))
import test_scrolldemo as ts  # noqa: E402

B = os.path.join(HERE, 'build')
PAGE = ts.PAGE
ts.INT_T = 384


def symbols():
    out = {}
    for line in open(os.path.join(B, 'miblit.map')):
        a, _, name = line.strip().partition('=')
        if name:
            out[name] = int(a, 16)
    import re                     # the equs (the map has labels only): numbers, or BIMG+ART_PAGES
    for f in (os.path.join('build', 'data.asm'), 'miblit.asm'):
        for m in re.finditer(r'^(\w+):\s+equ\s+([\w+]+)', open(os.path.join(HERE, f)).read(), re.M):
            v = 0
            for t in m.group(2).split('+'):
                v += out[t] if t in out else int(t, 16) if t.lower().startswith('0x') else int(t)
            out[m.group(1)] = v
    return out


class Sam(ts.Sam):
    def __init__(self, version):
        ts.symbols = symbols
        ts.HERE = B
        import shutil
        shutil.copy(os.path.join(B, 'miblit.bin'), os.path.join(B, 'program.bin'))
        self.version = version
        super().__init__()
        self.ram = [bytearray(PAGE) for _ in range(32)]
        prog = open(os.path.join(B, 'miblit.bin'), 'rb').read()
        art = open(os.path.join(B, 'art.bin'), 'rb').read()
        self.art = art
        mus = bytes((i * 7) & 255 for i in range(128 * 1024))
        data = prog + bytes(0x8000 - len(prog)) + art + mus
        self.mus = mus
        for i in range(0, len(data), PAGE):
            self.ram[4 + i // PAGE][:len(data[i:i + PAGE])] = data[i:i + PAGE]
        self.map_in()
        self.se = {}
        self.se_idx = 0

    def out(self, p, v):
        lo = p & 0xFF
        if lo == 0xC0:
            self.se_idx = v
            return
        if lo == 0xC1:
            self.se[self.se_idx] = v
            return
        super().out(p, v)

    def bl_read(self, i):
        if i == 1:
            return self.version
        return super().bl_read(i)

    def bl_go(self):
        r = self.reg
        mode = r[15]
        if not mode & 0x20:
            return super().bl_go()
        # see-through by nibble: KEY's low nibble; a byte with one see-through pixel is merged
        self.map_out()
        src = r[2] | (r[3] << 8) | (r[4] << 16)
        dst = r[5] | (r[6] << 8)
        w, h = r[7] or 256, r[8] or 256
        ss, ds = r[9] | (r[10] << 8), r[11] | (r[12] << 8)
        k = r[14] & 15
        n = 0
        for y in range(h):
            for x in range(w):
                a = src + y * ss + x
                b = self.ext.setdefault((a >> 14) & 255, bytearray(PAGE))[a & (PAGE - 1)]
                hi, lo = b >> 4, b & 15
                if hi == k and lo == k:
                    continue
                d = (dst + y * ds + x) & 0xFFFF
                st = self.mapped[d >> 14]
                o = st[d & (PAGE - 1)]
                if hi == k:
                    b = (o & 0xF0) | lo
                elif lo == k:
                    b = (hi << 4) | (o & 0x0F)
                st[d & (PAGE - 1)] = b
                n += 1
        self.busy_until = self.t + n * 6 + 60
        self.jobs.append(dict(t=self.t, src=src, dst=dst, w=w, h=h, ss=ss, ds=ds, mode=mode, hmpr=self.hmpr))
        self.map_in()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', type=int, default=5)
    ap.add_argument('--png')
    ap.add_argument('--frames', type=int, default=600)
    ap.add_argument('--shots', type=lambda t: set(map(int, t.split(','))), default=set())
    a = ap.parse_args()
    s = Sam(a.version)
    sym = s.sym
    errors = []

    def check(c, what):
        print(('ok:   ' if c else 'FAIL: ') + what)
        if not c:
            errors.append(what)

    if a.png:
        os.makedirs(a.png, exist_ok=True)
    cams = []
    for f in range(a.frames):
        if s.frame():
            check(False, 'went back to BASIC early (frame %d)' % f)
            break
        s.map_out()
        v = s.ram[5]
        cams.append(v[sym['cam'] - 0x4000])
        if f == 200:              # (copying 21 pages in, interrupts off, takes ~2.4 s)
            v = s.ram[5]
            f0 = (v[sym['frames'] - 0x4000] | v[sym['frames'] - 0x4000 + 1] << 8, len(s.flips), f)
            ap_ = sym['ART_PAGES']
            ok = all(bytes(s.ext.get(32 + p, b'')) == s.art[p * PAGE:(p + 1) * PAGE] for p in range(5, ap_))
            check(ok, 'the patches, frames and pieces are in the board memory from page 37')
            room = b''.join(bytes(s.ext.get(32 + p, bytes(PAGE))) for p in range(5))
            import re
            rects = [tuple(map(int, m.groups())) for m in re.finditer(
                r'defb \d+,\d+,\d+,(\d+),(\d+),(\d+),(\d+),(\d+)   ; object', open(os.path.join(B, 'data.asm')).read())]
            inside = set()
            for xl, xh, y, wb, h in rects:
                for yy in range(y, y + h):
                    for xx in range(xl + 256 * xh, xl + 256 * xh + wb):
                        inside.add(yy * 512 + xx)
            diff = [i for i in range(144 * 512) if room[i] != s.art[i]]
            check(diff and all(i in inside for i in diff), 'the room in the board memory: objects changed (%d bytes), only where they are' % len(diff))
            ok = all(bytes(s.ext.get(32 + ap_ + p, b'')) == s.mus[p * PAGE:(p + 1) * PAGE] for p in range(8))
            check(ok, 'the music is in the board memory after it')
        if a.png and (f % 100 == 99 or f in a.shots):
            s.screen_png(os.path.join(a.png, 'v%d_f%04d.png' % (a.version, f + 1)))
    v = s.ram[5]
    n = a.frames - 1 - f0[2]
    frames = (v[sym['frames'] - 0x4000] | v[sym['frames'] - 0x4000 + 1] << 8) - f0[0]
    check(abs(frames - n) <= 1, 'each frame interrupt counted once (%d for %d)' % (frames, n))
    fl = len(s.flips) - f0[1]
    print('INFO: %.1f frames a second shown (the model has no memory contention)' % (fl * 50 / n))
    check(fl >= n // 4, 'the screens flip')
    check(set(p for _, p in s.flips[-10:]) == {6, 8}, 'flips between pages 6 and 8')
    check(len(set(cams)) > 5, 'the camera moves (%d..%d)' % (min(cams), max(cams)))
    mp = sym['MUSPG'] if 'MUSPG' in sym else 32 + sym['ART_PAGES']
    check(s.se.get(0x40) == 1 and s.se.get(2) == mp and s.se.get(0x12) == mp, 'SAMantha on, both channels from the music')
    mode = [j['mode'] for j in s.jobs if j['mode'] & 2]
    check(mode and all(m == (0x22 if a.version >= 4 else 2) for m in mode), 'actor jobs in mode %s' % sorted(set(mode)))
    s.space = True
    back = False
    for i in range(60):
        if i == 20:
            s.space = False
        if s.frame():
            back = True
            break
    check(back, 'SPACE goes back to BASIC')
    print('PASS' if not errors else 'FAIL (%d)' % len(errors))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
