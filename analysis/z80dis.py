"""Small Z80 disassembler (documented + common undocumented opcodes).
dis(mem, addr, rd) -> (text, length); rd(a) returns a byte."""
R = ['b', 'c', 'd', 'e', 'h', 'l', '(hl)', 'a']
RP = ['bc', 'de', 'hl', 'sp']
RP2 = ['bc', 'de', 'hl', 'af']
CC = ['nz', 'z', 'nc', 'c', 'po', 'pe', 'p', 'm']
ALU = ['add a,', 'adc a,', 'sub ', 'sbc a,', 'and ', 'xor ', 'or ', 'cp ']
ROT = ['rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', 'sll', 'srl']
IM = ['0', '0', '1', '2', '0', '0', '1', '2']
BLI = {(4, 0): 'ldi', (4, 1): 'cpi', (4, 2): 'ini', (4, 3): 'outi',
       (5, 0): 'ldd', (5, 1): 'cpd', (5, 2): 'ind', (5, 3): 'outd',
       (6, 0): 'ldir', (6, 1): 'cpir', (6, 2): 'inir', (6, 3): 'otir',
       (7, 0): 'lddr', (7, 1): 'cpdr', (7, 2): 'indr', (7, 3): 'otdr'}


def h8(v):
    return '&%02X' % v


def h16(v):
    return '&%04X' % v


def dis(rd, a):
    start = a
    pre = None
    op = rd(a)
    if op in (0xDD, 0xFD):
        pre = 'ix' if op == 0xDD else 'iy'
        a += 1
        op = rd(a)
    a += 1

    def imm8():
        nonlocal a
        v = rd(a); a += 1
        return v

    def imm16():
        nonlocal a
        v = rd(a) | rd(a + 1) << 8; a += 2
        return v

    disp = [None]

    def r(i, usedisp=True):
        if pre is None:
            return R[i]
        if i == 6:
            if disp[0] is None:
                disp[0] = imm8()
            d = disp[0] - 256 if disp[0] > 127 else disp[0]
            return '(%s%+d)' % (pre, d)
        if i in (4, 5) and usedisp:
            return pre + ('h' if i == 4 else 'l')
        return R[i]

    def rp(i):
        return pre if (i == 2 and pre) else RP[i]

    def rp2(i):
        return pre if (i == 2 and pre) else RP2[i]

    if op == 0xCB:
        if pre:
            disp[0] = imm8()
            op2 = imm8()
        else:
            op2 = imm8()
        x, y, z = op2 >> 6, (op2 >> 3) & 7, op2 & 7
        tgt = r(6) if pre else R[z]
        if x == 0:
            t = '%s %s' % (ROT[y], tgt)
        else:
            t = '%s %d,%s' % (['', 'bit', 'res', 'set'][x], y, tgt)
        return t, a - start
    if op == 0xED:
        op2 = imm8()
        x, y, z = op2 >> 6, (op2 >> 3) & 7, op2 & 7
        p, q = y >> 1, y & 1
        if x == 1:
            if z == 0:
                t = 'in %s(c)' % ('' if y == 6 else R[y] + ',')
            elif z == 1:
                t = 'out (c),%s' % ('0' if y == 6 else R[y])
            elif z == 2:
                t = ('sbc' if q == 0 else 'adc') + ' hl,' + RP[p]
            elif z == 3:
                v = imm16()
                t = 'ld (%s),%s' % (h16(v), RP[p]) if q == 0 else 'ld %s,(%s)' % (RP[p], h16(v))
            elif z == 4:
                t = 'neg'
            elif z == 5:
                t = 'reti' if y == 1 else 'retn'
            elif z == 6:
                t = 'im ' + IM[y]
            else:
                t = ['ld i,a', 'ld r,a', 'ld a,i', 'ld a,r', 'rrd', 'rld', 'nop', 'nop'][y]
        elif x == 2 and (y, z) in BLI:
            t = BLI[(y, z)]
        else:
            t = 'db &ED,%s' % h8(op2)
        return t, a - start
    x, y, z = op >> 6, (op >> 3) & 7, op & 7
    p, q = y >> 1, y & 1
    if x == 0:
        if z == 0:
            if y == 0: t = 'nop'
            elif y == 1: t = "ex af,af'"
            else:
                d = imm8(); d = d - 256 if d > 127 else d
                tg = h16((a + d) & 0xFFFF)
                t = 'djnz ' + tg if y == 2 else 'jr ' + tg if y == 3 else 'jr %s,%s' % (CC[y - 4], tg)
        elif z == 1:
            t = 'ld %s,%s' % (rp(p), h16(imm16())) if q == 0 else 'add %s,%s' % (rp(2), rp(p))
        elif z == 2:
            if q == 0:
                t = ['ld (bc),a', 'ld (de),a', None, None][p]
                if p == 2: t = 'ld (%s),%s' % (h16(imm16()), rp(2))
                if p == 3: t = 'ld (%s),a' % h16(imm16())
            else:
                t = ['ld a,(bc)', 'ld a,(de)', None, None][p]
                if p == 2: t = 'ld %s,(%s)' % (rp(2), h16(imm16()))
                if p == 3: t = 'ld a,(%s)' % h16(imm16())
        elif z == 3:
            t = ('inc ' if q == 0 else 'dec ') + rp(p)
        elif z in (4, 5):
            t = ('inc ' if z == 4 else 'dec ') + r(y)
        elif z == 6:
            tg = r(y)
            t = 'ld %s,%s' % (tg, h8(imm8()))
        else:
            t = ['rlca', 'rrca', 'rla', 'rra', 'daa', 'cpl', 'scf', 'ccf'][y]
    elif x == 1:
        if y == 6 and z == 6:
            t = 'halt'
        else:
            # with an index register, (ix+d) operands keep h/l plain
            if pre and (y == 6 or z == 6):
                t = 'ld %s,%s' % (r(y) if y == 6 else R[y], r(z) if z == 6 else R[z])
            else:
                t = 'ld %s,%s' % (r(y), r(z))
    elif x == 2:
        t = ALU[y] + r(z)
    else:
        if z == 0: t = 'ret ' + CC[y]
        elif z == 1:
            if q == 0: t = 'pop ' + rp2(p)
            else: t = ['ret', 'exx', 'jp (%s)' % rp(2), 'ld sp,%s' % rp(2)][p]
        elif z == 2: t = 'jp %s,%s' % (CC[y], h16(imm16()))
        elif z == 3:
            if y == 0: t = 'jp ' + h16(imm16())
            elif y == 2: t = 'out (%s),a' % h8(imm8())
            elif y == 3: t = 'in a,(%s)' % h8(imm8())
            elif y == 4: t = 'ex (sp),%s' % rp(2)
            elif y == 5: t = 'ex de,hl'
            elif y == 6: t = 'di'
            else: t = 'ei'
        elif z == 4: t = 'call %s,%s' % (CC[y], h16(imm16()))
        elif z == 5:
            t = 'push ' + rp2(p) if q == 0 else 'call ' + h16(imm16())
        elif z == 6: t = ALU[y] + h8(imm8())
        else: t = 'rst ' + h8(y * 8)
    return t, a - start


def listing(data, org, start=None, end=None):
    start = org if start is None else start
    end = org + len(data) if end is None else end

    def rd(x):
        i = x - org
        return data[i] if 0 <= i < len(data) else 0
    a = start
    out = []
    while a < end:
        t, n = dis(rd, a)
        out.append('%04X: %-12s %s' % (a, ' '.join('%02X' % rd(a + i) for i in range(n)), t))
        a += n
    return '\n'.join(out)


if __name__ == '__main__':
    import sys
    data = open(sys.argv[1], 'rb').read()
    org = int(sys.argv[2], 0)
    s = int(sys.argv[3], 0) if len(sys.argv) > 3 else None
    e = int(sys.argv[4], 0) if len(sys.argv) > 4 else None
    print(listing(data, org, s, e))
