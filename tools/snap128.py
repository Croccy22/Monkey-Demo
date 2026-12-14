#!/usr/bin/env python3
"""snap128.py - turn Spectrum snapshots into SAM Coupe files that run in the
Tang Nano board's Spectrum 128 mode.

    python3 snap128.py --rom48 48.rom [--rom128 128.rom] -o games.mgt game1.z80 game2.sna ...

Reads .z80 (versions 1, 2 and 3, 48K and 128K) and .sna (48K and 128K), and
Interface 2 cartridge ROMs (.rom, 16384 bytes: they need no Spectrum ROM).
Each snapshot becomes one SAM CODE file (about 146K): the loader, the
snapshot's registers, the ROM it needs and all eight 128K banks. They are
written to MGT disk images (.mgt, for SimCoupe or a Greaseweazle; five games
per disk: games.mgt, games_2.mgt ...). On the SAM:

    LOAD "NAME" CODE

The ROMs are not included with this tool: give it your own copies.
  --rom48   the 48K BASIC ROM (16384 bytes): used for every 48K snapshot and
            for 128K snapshots taken with the 48 BASIC ROM paged in (bit 4 of
            7FFD set), which is most games
  --rom128  the 128 editor ROM (ROM 0, 16384 bytes), only for 128K
            snapshots taken with it paged in. The board can't switch ROMs, so
            such games only work if they never need the other one.
48K snapshots run as a 128 with paging locked (7FFD = 30): exactly a 48K,
plus the AY.

Options:
  --stereo mono|abc|acb   set the AY's stereo mode for these games
                          (default: leave it as set from BASIC, mono after a reset)
  --base N                external page for bank 0 (default 240 = F0)
  --page N                SAM page the file loads to (default 4 = address 81920)
  --raw DIR               also write each file as raw data with its SAM
                          header details in the file name
"""

import argparse
import datetime
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOADER_SIZE = 0x0700
HDR_SIZE = 0x0100
FILE_SIZE = 0x0800 + 9 * 0x4000


class SnapError(Exception):
    pass


class Snap:
    def __init__(self):
        self.regs = dict(af=0, bc=0, de=0, hl=0, af2=0, bc2=0, de2=0, hl2=0,
                         ix=0, iy=0, sp=0, pc=0)
        self.i = 0
        self.r = 0
        self.iff = 0
        self.im = 1
        self.border = 0
        self.p7ffd = 0x30          # 48K: 48 ROM, locked, bank 0
        self.is128 = False
        self.ay = [0] * 16
        self.ay_sel = 0
        self.banks = {}            # bank number -> 16384 bytes
        self.cart = None           # an Interface 2 cartridge: its 16K, in place of the Spectrum ROM
        self.warnings = []


# ---------------------------------------------------------------- .z80
def z80_decompress(data, out_len=None, end_marker=False):
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        if end_marker and data[i:i + 4] == b'\x00\xed\xed\x00':
            break
        if i + 1 < n and data[i] == 0xED and data[i + 1] == 0xED:
            if i + 3 >= n:
                raise SnapError("bad compressed data")
            out += bytes([data[i + 3]]) * data[i + 2]
            i += 4
        else:
            out.append(data[i])
            i += 1
        if out_len is not None and len(out) >= out_len:
            break
    return bytes(out)


def read_z80(raw):
    if len(raw) < 30:
        raise SnapError("file too short for a .z80")
    s = Snap()
    h = raw
    a, f = h[0], h[1]
    bc, hl, pc, sp = struct.unpack_from('<HHHH', h, 2)
    s.i = h[10]
    flags1 = h[12] if h[12] != 255 else 1
    s.r = (h[11] & 0x7F) | ((flags1 & 1) << 7)
    s.border = (flags1 >> 1) & 7
    de, bc2, de2, hl2 = struct.unpack_from('<HHHH', h, 13)
    a2, f2 = h[21], h[22]
    iy, ix = struct.unpack_from('<HH', h, 23)
    s.iff = 1 if h[27] else 0
    s.im = h[29] & 3
    s.regs.update(af=(a << 8) | f, bc=bc, de=de, hl=hl, af2=(a2 << 8) | f2,
                  bc2=bc2, de2=de2, hl2=hl2, ix=ix, iy=iy, sp=sp, pc=pc)

    if pc != 0:
        # version 1: 48K only
        body = raw[30:]
        mem = z80_decompress(body, 49152, end_marker=True) if flags1 & 0x20 else body[:49152]
        if len(mem) != 49152:
            raise SnapError("48K data is %d bytes, not 49152" % len(mem))
        s.banks = {5: mem[0:16384], 2: mem[16384:32768], 0: mem[32768:49152]}
        return s

    extra = struct.unpack_from('<H', h, 30)[0]
    if extra not in (23, 54, 55):
        raise SnapError("unknown .z80 header length %d" % extra)
    version = 2 if extra == 23 else 3
    x = raw[32:32 + extra]
    s.regs['pc'] = struct.unpack_from('<H', x, 0)[0]
    hw = x[2]
    p7ffd = x[3]
    modify = x[5] & 0x80
    if version == 2:
        is128 = hw in (3, 4)
        name = {0: '48K', 1: '48K + IF1', 2: 'SamRam', 3: '128K', 4: '128K + IF1'}.get(hw, 'type %d' % hw)
    else:
        is128 = hw in (4, 5, 6, 7, 8, 9, 12, 13)
        name = {0: '48K', 1: '48K + IF1', 2: 'SamRam', 3: '48K + M.G.T.', 4: '128K', 5: '128K + IF1',
                6: '128K + M.G.T.', 7: '+3', 8: '+3', 9: 'Pentagon 128K', 10: 'Scorpion 256K',
                11: 'Didaktik+Kompakt', 12: '+2', 13: '+2A'}.get(hw, 'type %d' % hw)
    if hw in (2, 10, 11) or hw > 13:
        raise SnapError("snapshot is for a %s, not supported" % name)
    if hw in (7, 8, 13):
        s.warnings.append("snapshot is for a %s: its ROM and port 1FFD paging aren't available" % name)
        if version == 3 and extra >= 55 and x[54] & 0x07:
            raise SnapError("snapshot uses +3/+2A special paging (1FFD = %02X)" % x[54])
    if hw == 9:
        s.warnings.append("Pentagon snapshot: timing differs, may not run")
    if modify:
        s.warnings.append("the 'modified hardware' flag is set (16K or +2), ignored")
    s.is128 = is128
    s.p7ffd = p7ffd if is128 else 0x30
    s.ay_sel = x[6] & 0x0F
    s.ay = list(x[7:23])

    pos = 32 + extra
    while pos + 3 <= len(raw):
        blen, page = struct.unpack_from('<HB', raw, pos)
        pos += 3
        if blen == 0xFFFF:
            data = raw[pos:pos + 16384]
            pos += 16384
        else:
            data = z80_decompress(raw[pos:pos + blen], 16384)
            pos += blen
        if len(data) != 16384:
            raise SnapError("memory block %d is %d bytes" % (page, len(data)))
        if is128:
            if 3 <= page <= 10:
                s.banks[page - 3] = data
        else:
            bank = {8: 5, 4: 2, 5: 0}.get(page)
            if bank is not None:
                s.banks[bank] = data
    need = range(8) if is128 else (5, 2, 0)
    missing = [b for b in need if b not in s.banks]
    if missing:
        raise SnapError("memory banks missing: %s" % missing)
    return s


# ---------------------------------------------------------------- .sna
def read_sna(raw):
    if len(raw) not in (49179, 131103, 147487):
        raise SnapError("a .sna is 49179 (48K) or 131103/147487 (128K) bytes, this is %d" % len(raw))
    s = Snap()
    h = raw
    s.i = h[0]
    hl2, de2, bc2, af2, hl, de, bc, iy, ix = struct.unpack_from('<9H', h, 1)
    s.iff = 1 if h[19] & 4 else 0
    s.r = h[20]
    af, sp = struct.unpack_from('<HH', h, 21)
    s.im = h[25] & 3
    s.border = h[26] & 7
    s.regs.update(af=af, bc=bc, de=de, hl=hl, af2=af2, bc2=bc2, de2=de2, hl2=hl2, ix=ix, iy=iy, sp=sp)
    mem = h[27:27 + 49152]
    if len(raw) == 49179:
        s.banks = {5: mem[0:16384], 2: mem[16384:32768], 0: mem[32768:49152]}
        # the PC is on the stack (the snapshot was taken inside an interrupt)
        def rd(addr):
            return mem[addr - 0x4000] if addr >= 0x4000 else 0
        s.regs['pc'] = rd(sp) | (rd((sp + 1) & 0xFFFF) << 8)
        if sp < 0x4000:
            s.warnings.append("stack pointer in ROM: PC taken as %04X" % s.regs['pc'])
        s.regs['sp'] = (sp + 2) & 0xFFFF
        return s
    s.is128 = True
    pc, p7ffd, trdos = struct.unpack_from('<HBB', raw, 49179)
    s.regs['pc'] = pc
    s.p7ffd = p7ffd
    if trdos:
        s.warnings.append("TR-DOS ROM was paged in, ignored")
    top = p7ffd & 7
    s.banks = {5: mem[0:16384], 2: mem[16384:32768], top: mem[32768:49152]}
    pos = 49183
    for b in (0, 1, 3, 4, 6, 7):
        if b == top:
            continue
        s.banks[b] = raw[pos:pos + 16384]
        pos += 16384
    if pos != len(raw):
        # 147487 bytes: bank 2 or 5 was the paged bank and is stored again
        s.warnings.append("unusual .sna layout (%d bytes)" % len(raw))
    return s


# ---------------------------------------------------------------- cartridge
def read_cart(raw):
    """An Interface 2 cartridge: 16K that replaces the Spectrum's ROM. The
    Spectrum then starts as at power-on, from 0000 with interrupts off, so it
    runs as a 48K with the cartridge as its ROM and empty RAM. (IM 1: at
    power-on it's IM 0, which on a Spectrum and on the SAM reads FF from the
    bus, RST 38, the same thing.)"""
    if len(raw) != 16384:
        raise SnapError("a cartridge ROM is 16384 bytes, this is %d" % len(raw))
    s = Snap()
    s.cart = bytes(raw)
    s.regs.update(af=0xFFFF, sp=0xFFFF, pc=0)
    s.iff = 0
    s.im = 1
    s.banks = {5: bytes(16384), 2: bytes(16384), 0: bytes(16384)}
    return s


def read_snapshot(path):
    raw = open(path, 'rb').read()
    ext = os.path.splitext(path)[1].lower()
    if ext == '.z80':
        return read_z80(raw)
    if ext == '.sna':
        return read_sna(raw)
    if ext == '.rom':
        return read_cart(raw)
    raise SnapError("unknown snapshot type %s (use .z80, .sna or a cartridge .rom)" % ext)




# ---------------------------------------------------------------- loader check
def loader_check(s):
    """Warn about snapshots taken in BASIC with a loader still to run (e.g.
    PAUSE 0 before LOAD d*"..." CODE): the rest of the game would have to come
    from tape or disk, and BASIC may page in the 128's ROM 0, which the board
    can't switch. Such a snapshot has the PC in the ROM and a BASIC program
    containing LOAD."""
    b5 = s.banks.get(5)
    if b5 is None or s.regs['pc'] >= 0x4000:
        return
    prog = b5[0x1C53] | b5[0x1C54] << 8
    vars_ = b5[0x1C4B] | b5[0x1C4C] << 8
    if not (0x5C00 <= prog < vars_ <= 0x7FFF):
        return
    basic = bytes(b5[prog - 0x4000:vars_ - 0x4000])
    if 0xEF in basic:                            # the LOAD token
        s.warnings.append("PC %04X is in the ROM and the BASIC program still has LOADs to run: this looks like "
                          "a loader, not the game. Take the snapshot in an emulator once the game has loaded "
                          "(title screen or in-game)" % s.regs['pc'])

# ---------------------------------------------------------------- IM 2 guard
def im2_guard(s):
    """128K games with their IM 2 vector table at C000-FFFF (I >= C0) keep it
    in one bank and rely on the Spectrum's timing never to take an interrupt
    while another bank is paged in. On the SAM the CPU is faster and the
    interrupt lands elsewhere (Treasure Island Dizzy: bank 6 paged in, vector
    00 00, jump to 0000). Copy the table into every bank where that area is
    empty, pointing at EI : RET, so such an interrupt is skipped instead.
    Only bytes that are zero in the snapshot are ever written."""
    if not s.is128 or s.i < 0xC0:
        return []
    t0 = (s.i << 8) - 0xC000                    # table offset in a bank
    src = None
    for b in [s.p7ffd & 7] + list(range(8)):
        tab = s.banks.get(b)
        if tab is None:
            continue
        v = tab[t0]
        if v and all(x == v for x in tab[t0:t0 + 257]):
            src = b
            break
    if src is None:
        return []
    target = v * 0x101                          # e.g. FD -> FDFD
    if target < 0xC000 or (t0 <= target - 0xC000 <= t0 + 256) or (t0 <= target - 0xC000 + 1 <= t0 + 256):
        return []                               # handler outside C000-FFFF: nothing to guard
    to = target - 0xC000
    done = []
    skipped = []
    for b in range(8):
        if b == src or b not in s.banks:
            continue
        d = bytearray(s.banks[b])
        if any(d[t0:t0 + 257]) or any(d[to:to + 2]):
            if any(d[t0:t0 + 257]) and all(x == v for x in d[t0:t0 + 257]) and d[to:to + 2] != b'\x00\x00':
                continue                        # this bank already has the same table and a handler
            if b not in (2, 5):                 # also the 8000 and 4000 areas: always in use
                skipped.append(b)
            continue
        d[t0:t0 + 257] = bytes([v]) * 257
        d[to:to + 2] = b'\xFB\xC9'            # EI : RET
        s.banks[b] = bytes(d)
        done.append(b)
    if done:
        s.warnings.append("IM 2 guard: vector table %04X (-> %04X) copied into bank%s %s with EI:RET"
                          % (s.i << 8, target, 's' if len(done) > 1 else '', ','.join(map(str, done))))
    if skipped:
        s.warnings.append("IM 2 guard: bank%s %s already used at %04X-%04X, not patched: if the game crashes "
                          "to BASIC when it pages %s in, it needs a per-game patch"
                          % ('s' if len(skipped) > 1 else '', ','.join(map(str, skipped)), s.i << 8, (s.i << 8) + 256,
                             'one of those' if len(skipped) > 1 else 'it'))
    return done

# ---------------------------------------------------------------- port remap
REMAP_PORT = 0x3D
_OUTS = {0x41, 0x49, 0x51, 0x59, 0x61, 0x69, 0x71, 0x79, 0xA3, 0xAB, 0xB3, 0xBB}

def port_remap(s, new=REMAP_PORT, window=32):
    """On the SAM, any OUT to a port with low byte FD also sends a MIDI OUT
    byte, which raises a MIDI interrupt a few hundred us later: that is every
    AY write (FFFD/BFFD) and every 7FFD paging write. In Spectrum mode the
    board decodes these ports by A15/A14/A1 only, as a real 128 does, so the
    low byte can be anything with bit 1 clear. Change the FD in
        LD BC,#FFFD / #BFFD / #7FFD   (01 FD xx)
        LD C,#FD                      (0E FD)
    to 3D (a port nothing on the SAM uses) when an OUT (C) / OUTI / OUTD /
    OTIR / OTDR follows within 32 bytes, so it isn't data. Writes the game
    builds some other way still go to FD and the board's interrupt guard
    deals with them. The screen (first 6912 bytes of banks 5 and 7) is left
    alone."""
    total = 0
    per = []
    for b in sorted(s.banks):
        d = bytearray(s.banks[b])
        start = 0x1B00 if b in (5, 7) else 0
        n = 0
        i = start
        while i < len(d) - 2:
            ln = 0
            if d[i] == 0x01 and d[i + 1] == 0xFD and d[i + 2] in (0xFF, 0xBF, 0x7F):
                ln = 3
            elif d[i] == 0x0E and d[i + 1] == 0xFD:
                ln = 2
            if ln:
                w = d[i + ln:i + ln + window]
                if any(w[j] == 0xED and w[j + 1] in _OUTS for j in range(len(w) - 1)):
                    d[i + 1] = new
                    n += 1
                    i += ln
                    continue
            i += 1
        if n:
            s.banks[b] = bytes(d)
            per.append("%d in bank %d" % (n, b))
            total += n
    if total:
        s.warnings.append("port remap: %d AY/paging port load%s moved from FD (MIDI) to %02X: %s"
                          % (total, '' if total == 1 else 's', new, ', '.join(per)))
    elif s.is128:
        s.warnings.append("port remap: no AY/paging port loads found; the board's interrupt guard handles them")
    return total

# ---------------------------------------------------------------- SAM file
def build_file(s, loader, rom48, rom128, base, ctl):
    if s.cart is not None:
        rom = s.cart
    elif s.is128 and not (s.p7ffd & 0x10):
        if rom128 is None:
            raise SnapError("128K snapshot with the 128 ROM paged in (7FFD = %02X): needs --rom128" % s.p7ffd)
        rom = rom128
        s.warnings.append("runs with the 128 ROM: the game can't switch to the 48 BASIC ROM")
    else:
        if rom48 is None:
            raise SnapError("needs --rom48")
        rom = rom48
    hdr = bytearray(HDR_SIZE)
    hdr[0:4] = b'Z128'
    r = s.regs
    struct.pack_into('<10H', hdr, 0x04, r['af2'], r['bc2'], r['de2'], r['hl2'],
                     r['bc'], r['de'], r['hl'], r['ix'], r['iy'], r['af'])
    struct.pack_into('<HH', hdr, 0x18, r['sp'], r['pc'])
    hdr[0x1C] = s.i
    hdr[0x1D] = s.r & 0xFF
    hdr[0x1E] = s.iff
    hdr[0x1F] = s.im
    hdr[0x20] = s.border
    hdr[0x21] = s.p7ffd
    hdr[0x22] = s.ay_sel
    hdr[0x23] = base
    hdr[0x24] = ctl
    hdr[0x25] = 0x01 if s.is128 else 0x00
    hdr[0x30:0x40] = bytes(s.ay)
    out = bytearray(loader.ljust(LOADER_SIZE, b'\0'))
    out += hdr
    out += rom
    for b in range(8):
        out += s.banks.get(b, bytes(16384))
    assert len(out) == FILE_SIZE
    return bytes(out)


def sam_name(path, used):
    stem = os.path.splitext(os.path.basename(path))[0].upper()
    stem = re.sub(r'[^A-Z0-9]', '', stem) or 'GAME'
    name = stem[:10]
    n = 1
    while name in used:
        n += 1
        suffix = str(n)
        name = stem[:10 - len(suffix)] + suffix
    used.add(name)
    return name


# ---------------------------------------------------------------- MGT image
# Same layout as pyz80 writes: 80 tracks x 2 sides x 10 sectors x 512 bytes,
# directory in the first 4 tracks (20 sectors per track pair, 2 entries per
# sector), files after it, each sector ending in the next track/sector.
SPT = 10
DISK_SECTORS = 80 * 2 * SPT
DIR_SECTORS = 4 * SPT          # side 0 tracks 0-3


def dsk_at(track, side, sector):
    return (track * SPT * 2 + side * SPT + (sector - 1)) * 512


class MgtImage:
    def __init__(self):
        self.image = bytearray(DISK_SECTORS * 512)
        self.used = 0              # data sectors used after the directory
        self.nfiles = 0

    def free_sectors(self):
        return DISK_SECTORS - DIR_SECTORS - self.used

    @staticmethod
    def sectors_for(length):
        return -(-(length + 9) // 510)

    def add_code(self, name, data, page, offset, exec_page, exec_offset):
        img = self.image
        nsec = self.sectors_for(len(data))
        if nsec > self.free_sectors() or self.nfiles >= 80:
            raise SnapError("disk full")
        d = self.nfiles
        dirpos = dsk_at(d // (SPT * 2), 0, 1 + (d % (SPT * 2)) // 2) + 256 * (d % 2)
        self.nfiles += 1
        img[dirpos] = 19
        img[dirpos + 1:dirpos + 11] = name.ljust(10).encode('ascii')
        img[dirpos + 11] = nsec >> 8
        img[dirpos + 12] = nsec & 0xFF
        first = self.used
        start_side = (4 + first // SPT) // 80
        start_track = (4 + first // SPT) % 80
        start_sector = first % SPT + 1
        img[dirpos + 13] = start_track + 128 * start_side
        img[dirpos + 14] = start_sector
        for k in range(first, first + nsec):
            img[dirpos + 15 + k // 8] |= 1 << (k & 7)
        img[dirpos + 236] = page
        img[dirpos + 237] = offset & 0xFF
        img[dirpos + 238] = 0x80 + (offset >> 8)
        length = len(data)
        img[dirpos + 239] = length // 16384
        img[dirpos + 240] = length & 0xFF
        img[dirpos + 241] = (length % 16384) >> 8
        img[dirpos + 242] = exec_page
        img[dirpos + 243] = exec_offset & 0xFF
        img[dirpos + 244] = (exec_offset % 16384) // 256 + 128
        now = datetime.datetime.now()
        img[dirpos + 245:dirpos + 250] = bytes([now.day, now.month, now.year % 100 + 100, now.hour, now.minute])

        header = bytes([19, length & 0xFF, (length % 16384) >> 8, offset & 0xFF, 0x80 + (offset >> 8),
                        0, 0, length // 16384, page])
        stream = header + data
        track, side, sector = start_track, start_side, start_sector
        pos = 0
        while pos < len(stream):
            ip = dsk_at(track, side, sector)
            chunk = stream[pos:pos + 510]
            img[ip:ip + len(chunk)] = chunk
            pos += len(chunk)
            sector += 1
            if sector == SPT + 1:
                sector = 1
                track += 1
                if track == 80:
                    track = 0
                    side += 1
            if pos < len(stream):
                img[ip + 510] = track + 128 * side
                img[ip + 511] = sector
        self.used += nsec


# ---------------------------------------------------------------- main
def load_rom(path, what):
    if path is None:
        return None
    data = open(path, 'rb').read()
    if len(data) != 16384:
        sys.exit("%s ROM %s is %d bytes, not 16384" % (what, path, len(data)))
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description="Spectrum snapshots -> SAM Coupe files for the Tang Nano board's Spectrum 128 mode")
    ap.add_argument('snapshots', nargs='+')
    ap.add_argument('-o', '--out', default='games.mgt', help='disk image name (default games.mgt)')
    ap.add_argument('--rom48', help='48K BASIC ROM file (16384 bytes; not needed for cartridges)')
    ap.add_argument('--rom128', help='128 editor ROM file (ROM 0, 16384 bytes)')
    ap.add_argument('--no-im2-guard', action='store_true', help="don't add the IM 2 vector table to empty banks")
    ap.add_argument('--no-port-remap', action='store_true', help="leave AY/7FFD writes on port FD (the SAM's MIDI port)")
    ap.add_argument('--stereo', choices=['mono', 'abc', 'acb'], help='AY stereo mode for these games')
    ap.add_argument('--base', type=lambda v: int(v, 0), default=0xF0, help='external page for bank 0 (default 0xF0)')
    ap.add_argument('--page', type=int, default=4, help='SAM page to load at (default 4 = address 81920)')
    ap.add_argument('--raw', help='also write each file raw into this folder')
    ap.add_argument('--loader', default=os.path.join(HERE, 'loader.bin'))
    a = ap.parse_args(argv)

    if not 0 <= a.base <= 0xF7:
        sys.exit("--base must be 0..0xF7 (banks and the trampoline need 9 pages)")
    if not 2 <= a.page <= 31 - 9:
        sys.exit("--page must be 2..22")
    loader = open(a.loader, 'rb').read()
    if len(loader) > 0x0500:
        sys.exit("loader.bin is too big")
    rom48 = load_rom(a.rom48, '48K')
    rom128 = load_rom(a.rom128, '128')
    ctl = {None: 0xFF, 'mono': 0, 'abc': 2, 'acb': 4}[a.stereo]

    # Windows shells (PowerShell, cmd) don't expand *.z80 themselves
    paths = []
    for p in a.snapshots:
        if any(c in p for c in '*?['):
            found = sorted(glob.glob(p))
            if not found:
                print("%s: no files match" % p)
            paths += found
        else:
            paths.append(p)
    a.snapshots = paths

    disks = [MgtImage()]
    used_names = set()
    ok = 0
    for path in a.snapshots:
        try:
            s = read_snapshot(path)
            if not a.no_im2_guard:
                im2_guard(s)
            if not a.no_port_remap:
                port_remap(s)
            loader_check(s)
            data = build_file(s, loader, rom48, rom128, a.base, ctl)
        except (SnapError, OSError) as e:
            print("%s: %s - skipped" % (path, e))
            continue
        name = sam_name(path, used_names)
        if disks[-1].sectors_for(len(data)) > disks[-1].free_sectors() or disks[-1].nfiles >= 80:
            disks.append(MgtImage())
        disks[-1].add_code(name, data, a.page, 0, a.page + 1, 0)
        kind = "cartridge" if s.cart is not None else "128K" if s.is128 else "48K"
        print("%-10s <- %s (%s, PC %04X, 7FFD %02X)" % (name, os.path.basename(path), kind, s.regs['pc'], s.p7ffd))
        for w in s.warnings:
            print("           note: %s" % w)
        if a.raw:
            os.makedirs(a.raw, exist_ok=True)
            open(os.path.join(a.raw, name + '.bin'), 'wb').write(data)
        ok += 1

    if ok == 0:
        sys.exit("nothing converted")
    stem, ext = os.path.splitext(a.out)
    for n, d in enumerate(disks):
        out = a.out if n == 0 else "%s_%d%s" % (stem, n + 1, ext or '.mgt')
        if os.path.dirname(out):
            os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, 'wb').write(d.image)
        print("wrote %s (%d file%s)" % (out, d.nfiles, '' if d.nfiles == 1 else 's'))
    print('On the SAM: LOAD "NAME" CODE   (address %d)' % (16384 * (a.page + 1)))


if __name__ == '__main__':
    main()
