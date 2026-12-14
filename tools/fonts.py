#!/usr/bin/env python3
"""fonts.py - SAMterm's character sets, drawn for SAMterm (no font is copied).

Each character is 6 x 7 pixels: capitals and digits 5 rows tall, a row for
descenders, then a blank row between lines. Box drawing, blocks and shades
fill the whole 6 x 7 cell so they join up.

    fonts.py OUT_DIR       writes font6.bin: 256 characters x 7 bytes, one
                           byte a row, bit 5 the leftmost pixel (bits 7-6 0)
                           in the IBM PC (code page 437) layout: 32-126 as
                           ASCII, 128-255 the PC's box, block and shade
                           characters where SAMterm has them, else a box.
                           Also font6.png, to look at.
"""
import sys, os

W, H = 6, 7

# ---- ASCII 32-126: 5 columns drawn, the sixth is the gap
A = {
' ': ["     ", "     ", "     ", "     ", "     ", "     ", "     "],
'!': ["  #  ", "  #  ", "  #  ", "     ", "  #  ", "     ", "     "],
'"': [" # # ", " # # ", "     ", "     ", "     ", "     ", "     "],
'#': [" # # ", "#####", " # # ", "#####", " # # ", "     ", "     "],
'$': [" ####", "# #  ", " ### ", "  # #", "#### ", "     ", "     "],
'%': ["##  #", "## # ", "  #  ", " # ##", "#  ##", "     ", "     "],
'&': [" ##  ", "#  # ", " ## #", "#  # ", " ## #", "     ", "     "],
"'": ["  #  ", "  #  ", "     ", "     ", "     ", "     ", "     "],
'(': ["   # ", "  #  ", "  #  ", "  #  ", "   # ", "     ", "     "],
')': [" #   ", "  #  ", "  #  ", "  #  ", " #   ", "     ", "     "],
'*': ["     ", "# # #", " ### ", "# # #", "     ", "     ", "     "],
'+': ["     ", "  #  ", "#####", "  #  ", "     ", "     ", "     "],
',': ["     ", "     ", "     ", "     ", "  #  ", " #   ", "     "],
'-': ["     ", "     ", "#####", "     ", "     ", "     ", "     "],
'.': ["     ", "     ", "     ", "     ", "  #  ", "     ", "     "],
'/': ["    #", "   # ", "  #  ", " #   ", "#    ", "     ", "     "],
'0': [" ### ", "#  ##", "# # #", "##  #", " ### ", "     ", "     "],
'1': ["  #  ", " ##  ", "  #  ", "  #  ", " ### ", "     ", "     "],
'2': [" ### ", "#   #", "  ## ", " #   ", "#####", "     ", "     "],
'3': ["#### ", "    #", " ### ", "    #", "#### ", "     ", "     "],
'4': ["   # ", "  ## ", " # # ", "#####", "   # ", "     ", "     "],
'5': ["#####", "#    ", "#### ", "    #", "#### ", "     ", "     "],
'6': [" ### ", "#    ", "#### ", "#   #", " ### ", "     ", "     "],
'7': ["#####", "    #", "   # ", "  #  ", "  #  ", "     ", "     "],
'8': [" ### ", "#   #", " ### ", "#   #", " ### ", "     ", "     "],
'9': [" ### ", "#   #", " ####", "    #", " ### ", "     ", "     "],
':': ["     ", "  #  ", "     ", "  #  ", "     ", "     ", "     "],
';': ["     ", "  #  ", "     ", "  #  ", " #   ", "     ", "     "],
'<': ["   # ", "  #  ", " #   ", "  #  ", "   # ", "     ", "     "],
'=': ["     ", "#####", "     ", "#####", "     ", "     ", "     "],
'>': [" #   ", "  #  ", "   # ", "  #  ", " #   ", "     ", "     "],
'?': [" ### ", "#   #", "  ## ", "     ", "  #  ", "     ", "     "],
'@': [" ### ", "# ###", "# # #", "# ###", " ##  ", "     ", "     "],
'A': [" ### ", "#   #", "#####", "#   #", "#   #", "     ", "     "],
'B': ["#### ", "#   #", "#### ", "#   #", "#### ", "     ", "     "],
'C': [" ####", "#    ", "#    ", "#    ", " ####", "     ", "     "],
'D': ["#### ", "#   #", "#   #", "#   #", "#### ", "     ", "     "],
'E': ["#####", "#    ", "#### ", "#    ", "#####", "     ", "     "],
'F': ["#####", "#    ", "#### ", "#    ", "#    ", "     ", "     "],
'G': [" ####", "#    ", "#  ##", "#   #", " ####", "     ", "     "],
'H': ["#   #", "#   #", "#####", "#   #", "#   #", "     ", "     "],
'I': [" ### ", "  #  ", "  #  ", "  #  ", " ### ", "     ", "     "],
'J': ["  ###", "   # ", "   # ", "#  # ", " ##  ", "     ", "     "],
'K': ["#   #", "#  # ", "###  ", "#  # ", "#   #", "     ", "     "],
'L': ["#    ", "#    ", "#    ", "#    ", "#####", "     ", "     "],
'M': ["#   #", "## ##", "# # #", "#   #", "#   #", "     ", "     "],
'N': ["#   #", "##  #", "# # #", "#  ##", "#   #", "     ", "     "],
'O': [" ### ", "#   #", "#   #", "#   #", " ### ", "     ", "     "],
'P': ["#### ", "#   #", "#### ", "#    ", "#    ", "     ", "     "],
'Q': [" ### ", "#   #", "# # #", "#  # ", " ## #", "     ", "     "],
'R': ["#### ", "#   #", "#### ", "#  # ", "#   #", "     ", "     "],
'S': [" ####", "#    ", " ### ", "    #", "#### ", "     ", "     "],
'T': ["#####", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "     "],
'U': ["#   #", "#   #", "#   #", "#   #", " ### ", "     ", "     "],
'V': ["#   #", "#   #", "#   #", " # # ", "  #  ", "     ", "     "],
'W': ["#   #", "#   #", "# # #", "## ##", "#   #", "     ", "     "],
'X': ["#   #", " # # ", "  #  ", " # # ", "#   #", "     ", "     "],
'Y': ["#   #", " # # ", "  #  ", "  #  ", "  #  ", "     ", "     "],
'Z': ["#####", "   # ", "  #  ", " #   ", "#####", "     ", "     "],
'[': [" ### ", " #   ", " #   ", " #   ", " ### ", "     ", "     "],
'\\': ["#    ", " #   ", "  #  ", "   # ", "    #", "     ", "     "],
']': [" ### ", "   # ", "   # ", "   # ", " ### ", "     ", "     "],
'^': ["  #  ", " # # ", "#   #", "     ", "     ", "     ", "     "],
'_': ["     ", "     ", "     ", "     ", "     ", "#####", "     "],
'`': [" #   ", "  #  ", "     ", "     ", "     ", "     ", "     "],
'a': ["     ", " ### ", "    #", " ####", " ####", "     ", "     "],
'b': ["#    ", "#### ", "#   #", "#   #", "#### ", "     ", "     "],
'c': ["     ", " ####", "#    ", "#    ", " ####", "     ", "     "],
'd': ["    #", " ####", "#   #", "#   #", " ####", "     ", "     "],
'e': ["     ", " ### ", "#####", "#    ", " ####", "     ", "     "],
'f': ["  ## ", " #   ", "###  ", " #   ", " #   ", "     ", "     "],
'g': ["     ", " ####", "#   #", " ####", "    #", " ### ", "     "],
'h': ["#    ", "#### ", "#   #", "#   #", "#   #", "     ", "     "],
'i': ["  #  ", "     ", " ##  ", "  #  ", " ### ", "     ", "     "],
'j': ["   # ", "     ", "  ## ", "   # ", "   # ", " ##  ", "     "],
'k': ["#    ", "#  # ", "###  ", "#  # ", "#   #", "     ", "     "],
'l': [" ##  ", "  #  ", "  #  ", "  #  ", " ### ", "     ", "     "],
'm': ["     ", "## # ", "# # #", "# # #", "#   #", "     ", "     "],
'n': ["     ", "#### ", "#   #", "#   #", "#   #", "     ", "     "],
'o': ["     ", " ### ", "#   #", "#   #", " ### ", "     ", "     "],
'p': ["     ", "#### ", "#   #", "#### ", "#    ", "#    ", "     "],
'q': ["     ", " ####", "#   #", " ####", "    #", "    #", "     "],
'r': ["     ", "# ## ", "##   ", "#    ", "#    ", "     ", "     "],
's': ["     ", " ####", " ##  ", "   ##", "#### ", "     ", "     "],
't': [" #   ", "###  ", " #   ", " #   ", "  ## ", "     ", "     "],
'u': ["     ", "#   #", "#   #", "#   #", " ####", "     ", "     "],
'v': ["     ", "#   #", "#   #", " # # ", "  #  ", "     ", "     "],
'w': ["     ", "#   #", "# # #", "# # #", " # # ", "     ", "     "],
'x': ["     ", "#   #", " ### ", " ### ", "#   #", "     ", "     "],
'y': ["     ", "#   #", "#   #", " ####", "    #", " ### ", "     "],
'z': ["     ", "#####", "  ## ", " #   ", "#####", "     ", "     "],
'{': ["   ##", "  #  ", " ##  ", "  #  ", "   ##", "     ", "     "],
'|': ["  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     "],
'}': ["##   ", "  #  ", "  ## ", "  #  ", "##   ", "     ", "     "],
'~': ["     ", " #  #", "# ## ", "     ", "     ", "     ", "     "],
}

def rows_of(art):
    """5-wide art -> 7 rows of 6 bits (bit 5 leftmost)."""
    out = []
    for line in art:
        v = 0
        for i, ch in enumerate(line.ljust(5)[:5]):
            if ch == '#':
                v |= 1 << (5 - i)
        out.append(v)
    return out

# ---- the PC's box drawing: an arm from the centre to each edge, single (1)
# or double (2). Single lines run on row 3 / column 2, doubles on rows 2 and 4
# / columns 1 and 3. Where doubles meet, a line stops at the nearer line of
# the other pair if an arm continues beyond it, else runs on to the farther.
def box(up, down, left, right, W=W, vc=None):
    vc = vc or {1: [2], 2: [1, 3]}
    g = [[0] * W for _ in range(H)]
    def hrows(t): return {1: [3], 2: [2, 4]}.get(t, [])
    def vcols(t): return vc.get(t, [])
    near_l, far_l = vc[2][0], vc[2][1]
    vt, ht = max(up, down), max(left, right)
    def h_reach(y, side):                 # how far a horizontal line goes into the centre
        if vt != 2: return vc[1][0]
        blocked = (up and down) if y == 3 else (up if y == 2 else down)
        near, far = (near_l, far_l) if side == 'L' else (far_l, near_l)
        return near if blocked else far
    def v_reach(x, side):
        if ht != 2: return 3
        blocked = (left and right) if x == 2 else (left if x == 1 else right)
        near, far = (2, 4) if side == 'U' else (4, 2)
        return near if blocked else far
    for y in hrows(left):
        for x in range(0, h_reach(y, 'L') + 1): g[y][x] = 1
    for y in hrows(right):
        for x in range(h_reach(y, 'R'), W): g[y][x] = 1
    for x in vcols(up):
        for y in range(0, v_reach(x, 'U') + 1): g[y][x] = 1
    for x in vcols(down):
        for y in range(v_reach(x, 'D'), H): g[y][x] = 1
    return [sum(g[y][x] << (W - 1 - x) for x in range(W)) for y in range(H)]

# code page 437 positions: (up, down, left, right)
BOX = {
    0xB3: (1, 1, 0, 0), 0xB4: (1, 1, 1, 0), 0xB5: (1, 1, 2, 0), 0xB6: (2, 2, 1, 0),
    0xB7: (0, 2, 1, 0), 0xB8: (0, 1, 2, 0), 0xB9: (2, 2, 2, 0), 0xBA: (2, 2, 0, 0),
    0xBB: (0, 2, 2, 0), 0xBC: (2, 0, 2, 0), 0xBD: (2, 0, 1, 0), 0xBE: (1, 0, 2, 0),
    0xBF: (0, 1, 1, 0), 0xC0: (1, 0, 0, 1), 0xC1: (1, 0, 1, 1), 0xC2: (0, 1, 1, 1),
    0xC3: (1, 1, 0, 1), 0xC4: (0, 0, 1, 1), 0xC5: (1, 1, 1, 1), 0xC6: (1, 1, 0, 2),
    0xC7: (2, 2, 0, 1), 0xC8: (2, 0, 0, 2), 0xC9: (0, 2, 0, 2), 0xCA: (2, 0, 2, 2),
    0xCB: (0, 2, 2, 2), 0xCC: (2, 2, 0, 2), 0xCD: (0, 0, 2, 2), 0xCE: (2, 2, 2, 2),
    0xCF: (1, 0, 2, 2), 0xD0: (2, 0, 1, 1), 0xD1: (0, 1, 2, 2), 0xD2: (0, 2, 1, 1),
    0xD3: (2, 0, 0, 1), 0xD4: (1, 0, 0, 2), 0xD5: (0, 1, 0, 2), 0xD6: (0, 2, 0, 1),
    0xD7: (2, 2, 1, 1), 0xD8: (1, 1, 2, 2), 0xD9: (1, 0, 1, 0), 0xDA: (0, 1, 0, 1),
}

def fill(fn):
    return [sum((1 if fn(x, y) else 0) << (5 - x) for x in range(W)) for y in range(H)]

BLOCKS = {
    0xDB: fill(lambda x, y: True),                         # full block
    0xDC: fill(lambda x, y: y >= 4),                       # lower half (rows 4-6 of 7)
    0xDD: fill(lambda x, y: x < 3),                        # left half
    0xDE: fill(lambda x, y: x >= 3),                       # right half
    0xDF: fill(lambda x, y: y < 4),                        # upper half
    0xB0: fill(lambda x, y: (x + 2 * y) % 4 == 0),         # light shade
    0xB1: fill(lambda x, y: (x + y) % 2 == 0),             # medium shade
    0xB2: fill(lambda x, y: (x + 2 * y) % 4 != 0),         # dark shade
    0xFE: fill(lambda x, y: 1 <= x <= 4 and 2 <= y <= 4),  # small square
    0xF9: fill(lambda x, y: x in (2, 3) and y == 3),       # middle dot
    0xFA: fill(lambda x, y: x == 2 and y == 3),            # small dot
}

# a few more PC characters BBSes use, drawn in the 5-wide style
EXTRA = {
    0x10: ["#    ", "###  ", "#####", "###  ", "#    ", "     ", "     "],   # right triangle
    0x11: ["    #", "  ###", "#####", "  ###", "    #", "     ", "     "],   # left triangle
    0x1E: ["  #  ", "  #  ", " ### ", " ### ", "#####", "     ", "     "],   # up triangle
    0x1F: ["#####", " ### ", " ### ", "  #  ", "  #  ", "     ", "     "],   # down triangle
    0x18: ["  #  ", " ### ", "# # #", "  #  ", "  #  ", "     ", "     "],   # up arrow
    0x19: ["  #  ", "  #  ", "# # #", " ### ", "  #  ", "     ", "     "],   # down arrow
    0x1A: ["     ", "   # ", "#####", "   # ", "     ", "     ", "     "],   # right arrow
    0x1B: ["     ", " #   ", "#####", " #   ", "     ", "     ", "     "],   # left arrow
    0x03: [" # # ", "#####", "#####", " ### ", "  #  ", "     ", "     "],   # heart
    0x04: ["  #  ", " ### ", "#####", " ### ", "  #  ", "     ", "     "],   # diamond
    0x05: ["  #  ", " # # ", "#####", " # # ", "  #  ", "     ", "     "],   # club (simplified)
    0x06: ["  #  ", " ### ", "#####", "  #  ", " ### ", "     ", "     "],   # spade
    0x07: ["     ", " ### ", " ### ", " ### ", "     ", "     ", "     "],   # bullet
    0x9C: ["  ## ", " #  #", "###  ", " #   ", "#####", "     ", "     "],   # pound sign
    0xF8: [" ##  ", "#  # ", " ##  ", "     ", "     ", "     ", "     "],   # degree
    0xF1: ["  #  ", "#####", "  #  ", "     ", "#####", "     ", "     "],   # plus-minus
    0xFB: ["   ##", "   # ", "#  # ", " # # ", "  #  ", "     ", "     "],   # square root / tick
    0xAE: ["     ", "  # #", " # # ", "  # #", "     ", "     ", "     "],   # <<
    0xAF: ["     ", "# #  ", " # # ", "# #  ", "     ", "     ", "     "],   # >>
}

MISSING = [0b111110, 0b100010, 0b100010, 0b100010, 0b111110, 0, 0]

def font6():
    f = [list(MISSING) for _ in range(256)]
    f[0] = [0] * H
    f[32] = [0] * H
    for ch, art in A.items():
        f[ord(ch)] = rows_of(art)
    for code, art in EXTRA.items():
        f[code] = rows_of(art)
    for code, parts in BOX.items():
        f[code] = box(*parts)
    for code, rows in BLOCKS.items():
        f[code] = rows
    f[0xFF] = [0] * H                                     # non-breaking space
    return f

# ---------------------------------------------------------------- 4 x 7 (ANSI 64)
# 3 columns drawn, the fourth the gap; bit 3 is the leftmost pixel.
A4 = {
' ': [], '!': [".#.", ".#.", ".#.", "...", ".#."], '"': ["#.#", "#.#"],
'#': ["#.#", "###", "#.#", "###", "#.#"], '$': [".##", "##.", "###", ".##", "##."],
'%': ["#.#", "..#", ".#.", "#..", "#.#"], '&': [".#.", "#.#", ".#.", "#.#", ".##"],
"'": [".#.", ".#."], '(': ["..#", ".#.", ".#.", ".#.", "..#"], ')': ["#..", ".#.", ".#.", ".#.", "#.."],
'*': ["...", "#.#", ".#.", "#.#"], '+': ["...", ".#.", "###", ".#."], ',': ["...", "...", "...", ".#.", "#.."],
'-': ["...", "...", "###"], '.': ["...", "...", "...", "...", ".#."], '/': ["..#", "..#", ".#.", "#..", "#.."],
'0': ["###", "#.#", "#.#", "#.#", "###"], '1': [".#.", "##.", ".#.", ".#.", "###"],
'2': ["##.", "..#", ".#.", "#..", "###"], '3': ["##.", "..#", ".#.", "..#", "##."],
'4': ["#.#", "#.#", "###", "..#", "..#"], '5': ["###", "#..", "##.", "..#", "##."],
'6': [".##", "#..", "###", "#.#", "###"], '7': ["###", "..#", ".#.", ".#.", ".#."],
'8': ["###", "#.#", "###", "#.#", "###"], '9': ["###", "#.#", "###", "..#", "##."],
':': ["...", ".#.", "...", ".#."], ';': ["...", ".#.", "...", ".#.", "#.."],
'<': ["..#", ".#.", "#..", ".#.", "..#"], '=': ["...", "###", "...", "###"], '>': ["#..", ".#.", "..#", ".#.", "#.."],
'?': ["##.", "..#", ".#.", "...", ".#."], '@': [".#.", "#.#", "###", "#..", ".##"],
'A': [".#.", "#.#", "###", "#.#", "#.#"], 'B': ["##.", "#.#", "##.", "#.#", "##."],
'C': [".##", "#..", "#..", "#..", ".##"], 'D': ["##.", "#.#", "#.#", "#.#", "##."],
'E': ["###", "#..", "##.", "#..", "###"], 'F': ["###", "#..", "##.", "#..", "#.."],
'G': [".##", "#..", "#.#", "#.#", ".##"], 'H': ["#.#", "#.#", "###", "#.#", "#.#"],
'I': ["###", ".#.", ".#.", ".#.", "###"], 'J': ["..#", "..#", "..#", "#.#", ".#."],
'K': ["#.#", "#.#", "##.", "#.#", "#.#"], 'L': ["#..", "#..", "#..", "#..", "###"],
'M': ["#.#", "###", "###", "#.#", "#.#"], 'N': ["##.", "#.#", "#.#", "#.#", "#.#"],
'O': [".#.", "#.#", "#.#", "#.#", ".#."], 'P': ["##.", "#.#", "##.", "#..", "#.."],
'Q': [".#.", "#.#", "#.#", "##.", ".##"], 'R': ["##.", "#.#", "##.", "#.#", "#.#"],
'S': [".##", "#..", ".#.", "..#", "##."], 'T': ["###", ".#.", ".#.", ".#.", ".#."],
'U': ["#.#", "#.#", "#.#", "#.#", "###"], 'V': ["#.#", "#.#", "#.#", "#.#", ".#."],
'W': ["#.#", "#.#", "###", "###", "#.#"], 'X': ["#.#", "#.#", ".#.", "#.#", "#.#"],
'Y': ["#.#", "#.#", ".#.", ".#.", ".#."], 'Z': ["###", "..#", ".#.", "#..", "###"],
'[': ["##.", "#..", "#..", "#..", "##."], '\\': ["#..", "#..", ".#.", "..#", "..#"],
']': [".##", "..#", "..#", "..#", ".##"], '^': [".#.", "#.#"], '_': ["...", "...", "...", "...", "...", "###"],
'`': ["#..", ".#."],
'a': ["...", ".##", "#.#", "#.#", ".##"], 'b': ["#..", "##.", "#.#", "#.#", "##."],
'c': ["...", ".##", "#..", "#..", ".##"], 'd': ["..#", ".##", "#.#", "#.#", ".##"],
'e': ["...", ".#.", "###", "#..", ".##"], 'f': ["..#", ".#.", "###", ".#.", ".#."],
'g': ["...", ".##", "#.#", ".##", "..#", "##."], 'h': ["#..", "##.", "#.#", "#.#", "#.#"],
'i': [".#.", "...", ".#.", ".#.", ".#."], 'j': ["..#", "...", "..#", "..#", "..#", "##."],
'k': ["#..", "#.#", "##.", "##.", "#.#"], 'l': ["##.", ".#.", ".#.", ".#.", "###"],
'm': ["...", "##.", "###", "#.#", "#.#"], 'n': ["...", "##.", "#.#", "#.#", "#.#"],
'o': ["...", ".#.", "#.#", "#.#", ".#."], 'p': ["...", "##.", "#.#", "##.", "#..", "#.."],
'q': ["...", ".##", "#.#", ".##", "..#", "..#"], 'r': ["...", "#.#", "##.", "#..", "#.."],
's': ["...", ".##", "#..", "..#", "##."], 't': [".#.", "###", ".#.", ".#.", "..#"],
'u': ["...", "#.#", "#.#", "#.#", ".##"], 'v': ["...", "#.#", "#.#", "#.#", ".#."],
'w': ["...", "#.#", "#.#", "###", "###"], 'x': ["...", "#.#", ".#.", ".#.", "#.#"],
'y': ["...", "#.#", "#.#", ".##", "..#", "##."], 'z': ["...", "###", ".##", "##.", "###"],
'{': [".##", ".#.", "#..", ".#.", ".##"], '|': [".#.", ".#.", ".#.", ".#.", ".#.", ".#."],
'}': ["##.", ".#.", "..#", ".#.", "##."], '~': ["...", ".##", "##."],
}
EXTRA4 = {
    0x10: ["#..", "##.", "###", "##.", "#.."], 0x11: ["..#", ".##", "###", ".##", "..#"],
    0x1E: ["...", ".#.", ".#.", "###", "###"], 0x1F: ["###", "###", ".#.", ".#.", "..."],
    0x18: [".#.", "###", ".#.", ".#.", ".#."], 0x19: [".#.", ".#.", ".#.", "###", ".#."],
    0x1A: ["...", "..#", "###", "..#"], 0x1B: ["...", "#..", "###", "#.."],
    0x03: ["#.#", "###", "###", ".#."], 0x04: [".#.", "###", "###", ".#."],
    0x05: [".#.", "###", ".#.", "###"], 0x06: [".#.", "###", "###", ".#.", "###"],
    0x07: ["...", ".#.", "###", ".#."], 0x9C: [".##", ".#.", "###", ".#.", "###"],
    0xF8: [".#.", "#.#", ".#."], 0xF1: [".#.", "###", ".#.", "...", "###"],
    0xAE: ["...", ".#.", "#.#", ".#."], 0xAF: ["...", "#.#", ".#.", "#.#"],
}

def rows_of3(art):
    out = []
    for y in range(H):
        line = art[y] if y < len(art) else ""
        v = 0
        for i, ch in enumerate(line.ljust(3)[:3]):
            if ch == '#':
                v |= 1 << (3 - i)
        out.append(v)
    return out

def fill4(fn):
    return [sum((1 if fn(x, y) else 0) << (3 - x) for x in range(4)) for y in range(H)]

def font4():
    missing = rows_of3(["###", "#.#", "#.#", "#.#", "###"])
    f = [list(missing) for _ in range(256)]
    f[0] = [0] * H
    for ch, art in A4.items():
        f[ord(ch)] = rows_of3(art)
    for code, art in EXTRA4.items():
        f[code] = rows_of3(art)
    vc4 = {1: [1], 2: [0, 2]}
    for code, parts in BOX.items():
        f[code] = box(*parts, W=4, vc=vc4)
    f[0xDB] = fill4(lambda x, y: True)
    f[0xDC] = fill4(lambda x, y: y >= 4)
    f[0xDD] = fill4(lambda x, y: x < 2)
    f[0xDE] = fill4(lambda x, y: x >= 2)
    f[0xDF] = fill4(lambda x, y: y < 4)
    f[0xB0] = fill4(lambda x, y: (x + 2 * y) % 4 == 0)
    f[0xB1] = fill4(lambda x, y: (x + y) % 2 == 0)
    f[0xB2] = fill4(lambda x, y: (x + 2 * y) % 4 != 0)
    f[0xFE] = fill4(lambda x, y: 1 <= x <= 2 and 2 <= y <= 4)
    f[0xF9] = fill4(lambda x, y: x == 1 and y == 3)
    f[0xFA] = fill4(lambda x, y: x == 1 and y == 3)
    f[0xFF] = [0] * H
    return f

# ---------------------------------------------------------------- PETSCII
# SAMterm's own drawings of the C64's two character sets (screen codes 0-127;
# 128-255 are the same in reverse, made by the program). 6 x 7, like font6:
# letters, digits and punctuation come from font6; the graphics fill the cell.
def g6(art):
    """6-wide art (7 rows) -> rows"""
    out = []
    for y in range(H):
        line = art[y] if y < len(art) else ""
        out.append(sum(1 << (5 - i) for i, ch in enumerate(line.ljust(6)[:6]) if ch == '#'))
    return out

def f6(fn):
    return [sum((1 if fn(x, y) else 0) << (5 - x) for x in range(W)) for y in range(H)]

HL = lambda y: f6(lambda x, yy: yy == y)            # a horizontal line on row y
VL = lambda x: f6(lambda xx, y: xx == x)            # a vertical line in column x

PET_GFX = {                                         # screen codes 64-127, upper case set
    64: HL(3), 65: g6(["  #   ", " ###  ", "##### ", "##### ", "  #   ", " ###  ", "      "]),   # spade
    66: VL(2), 67: HL(3), 68: HL(2), 69: HL(1), 70: HL(4), 71: VL(1), 72: VL(3),
    73: g6(["      ", "      ", "      ", "###   ", "   #  ", "   #  ", "   #  "]),               # rounded corner, down-left
    74: g6(["  #   ", "  #   ", "  #   ", "   ###", "      ", "      ", "      "]),               # up-right
    75: g6(["  #   ", "  #   ", "  #   ", "##    ", "      ", "      ", "      "]),               # up-left
    76: f6(lambda x, y: x == 0 or y == 6),                                                         # corner, bottom left
    77: f6(lambda x, y: abs(x - y * 5 / 6) < 0.6),                                                # diagonal \
    78: f6(lambda x, y: abs(x - (5 - y * 5 / 6)) < 0.6),                                          # diagonal /
    79: f6(lambda x, y: x == 0 or y == 0),                                                         # corner, top left
    80: f6(lambda x, y: x == 5 or y == 0),                                                         # corner, top right
    81: g6(["      ", " #### ", "######", "######", "######", " #### ", "      "]),               # ball
    82: HL(5),
    83: g6([" # #  ", "##### ", "##### ", " ###  ", "  #   ", "      ", "      "]),               # heart
    84: VL(1),
    85: g6(["      ", "      ", "      ", "   ###", "  #   ", "  #   ", "  #   "]),               # rounded corner, down-right
    86: f6(lambda x, y: abs(x - y * 5 / 6) < 0.6 or abs(x - (5 - y * 5 / 6)) < 0.6),             # cross
    87: g6(["      ", " #### ", "#    #", "#    #", "#    #", " #### ", "      "]),               # circle
    88: g6(["  #   ", " ###  ", "  #   ", "# # # ", "##### ", "  #   ", " ###  "]),               # club
    89: VL(4),
    90: g6(["  #   ", " ###  ", "##### ", " ###  ", "  #   ", "      ", "      "]),               # diamond
    91: f6(lambda x, y: x == 2 or y == 3),                                                         # cross lines
    92: f6(lambda x, y: x < 3 and (x + y) % 2 == 0),                                               # left half checker
    93: VL(2),
    94: g6(["      ", "######", " #  # ", " #  # ", " #  # ", " #  ##", "      "]),               # pi
    95: f6(lambda x, y: x >= y * 5 / 6),                                                           # triangle, top right
    96: [0] * H,
    97: f6(lambda x, y: x < 3),                                                                    # left half
    98: f6(lambda x, y: y >= 4),                                                                   # lower half
    99: HL(0), 100: HL(6), 101: VL(0),
    102: f6(lambda x, y: (x + y) % 2 == 0),                                                        # checker
    103: VL(5),
    104: f6(lambda x, y: y >= 4 and (x + y) % 2 == 0),                                             # lower half checker
    105: f6(lambda x, y: x <= 5 - y * 5 / 6),                                                       # triangle, top left
    106: f6(lambda x, y: x >= 4),                                                                  # right quarter
    107: f6(lambda x, y: x == 2 or (y == 3 and x >= 2)),                                           # |-
    108: f6(lambda x, y: x >= 3 and y >= 4),                                                       # quadrant, lower right
    109: f6(lambda x, y: (x == 2 and y <= 3) or (y == 3 and x >= 2)),                              # bottom left corner line
    110: f6(lambda x, y: (y == 3 and x <= 2) or (x == 2 and y >= 3)),                              # top right corner line
    111: f6(lambda x, y: y >= 5),                                                                  # lower quarter
    112: f6(lambda x, y: (y == 3 and x >= 2) or (x == 2 and y >= 3)),                              # top left corner line
    113: f6(lambda x, y: y == 3 or (x == 2 and y <= 3)),                                           # _|_
    114: f6(lambda x, y: y == 3 or (x == 2 and y >= 3)),                                           # T
    115: f6(lambda x, y: x == 2 or (y == 3 and x <= 2)),                                           # -|
    116: f6(lambda x, y: x <= 1),                                                                  # left quarter
    117: f6(lambda x, y: x <= 2),                                                                  # left 3/8
    118: f6(lambda x, y: x >= 3),                                                                  # right 3/8
    119: f6(lambda x, y: y <= 1),                                                                  # upper quarter
    120: f6(lambda x, y: y <= 2),                                                                  # upper 3/8
    121: f6(lambda x, y: y >= 4),                                                                  # lower 3/8
    122: f6(lambda x, y: (x == 5) or (y == 6)),                                                     # corner, bottom right
    123: f6(lambda x, y: x < 3 and y >= 4),                                                        # quadrant, lower left
    124: f6(lambda x, y: x >= 3 and y < 4),                                                        # quadrant, upper right
    125: f6(lambda x, y: (x == 2 and y <= 3) or (y == 3 and x <= 2)),                              # bottom right corner line
    126: f6(lambda x, y: x < 3 and y < 4),                                                         # quadrant, upper left
    127: f6(lambda x, y: (x < 3 and y < 4) or (x >= 3 and y >= 4)),                               # quadrants, diagonal
}
PET_LOWER_GFX = {                                   # where the lower case set differs
    91: PET_GFX[91], 92: PET_GFX[92], 93: PET_GFX[93],
    94: f6(lambda x, y: (x + y) % 2 == 0 and x >= y * 5 / 6),                                     # checker triangle
    95: f6(lambda x, y: (x - y) % 3 == 0),                                                        # diagonal stripes
    122: g6(["      ", "     #", "    # ", "#  #  ", " ##   ", "  #   ", "      "]),               # tick
}
PET_POUND = g6(["  ##  ", " #  # ", "###   ", " #    ", "######", "      ", "      "])
PET_UP = g6(["  #   ", " ###  ", "# # # ", "  #   ", "  #   ", "  #   ", "      "])
PET_LEFT = g6(["      ", "  #   ", " #    ", "######", " #    ", "  #   ", "      "])

def petscii():
    """two sets of 128 screen codes: upper case + graphics, then lower + upper case"""
    f = font6()
    up = [[0] * H for _ in range(128)]
    lo = [[0] * H for _ in range(128)]
    for c in range(32, 64):
        up[c] = list(f[c]); lo[c] = list(f[c])
    up[0] = list(f[ord('@')]); lo[0] = list(f[ord('@')])
    for i in range(26):
        up[1 + i] = list(f[ord('A') + i])
        lo[1 + i] = list(f[ord('a') + i])
        lo[65 + i] = list(f[ord('A') + i])
    for t in (up, lo):
        t[27] = list(f[ord('[')]); t[29] = list(f[ord(']')])
        t[28] = PET_POUND; t[30] = PET_UP; t[31] = PET_LEFT
    for c, rows in PET_GFX.items():
        up[c] = rows
        if not 65 <= c <= 90:
            lo[c] = rows
    for c, rows in PET_LOWER_GFX.items():
        lo[c] = rows
    lo[64] = PET_GFX[64]
    return up, lo

def png(font, path, scale=4):
    try:
        from PIL import Image
    except ImportError:
        return
    img = Image.new('L', (16 * (W + 1) * scale, 16 * (H + 1) * scale), 40)
    px = img.load()
    for c in range(256):
        ox, oy = (c % 16) * (W + 1), (c // 16) * (H + 1)
        for y in range(H):
            for x in range(W):
                v = 255 if font[c][y] & (1 << (5 - x)) else 0
                for sy in range(scale):
                    for sx in range(scale):
                        px[(ox + x) * scale + sx, (oy + y) * scale + sy] = v
    img.save(path)

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    f = font6()
    open(os.path.join(out, 'font6.bin'), 'wb').write(bytes(b for g in f for b in g))
    png(f, os.path.join(out, 'font6.png'))
    f4 = font4()
    open(os.path.join(out, 'font4.bin'), 'wb').write(bytes(b for g in f4 for b in g))
    up, lo = petscii()
    open(os.path.join(out, 'petscii.bin'), 'wb').write(bytes(b for g in up + lo for b in g))
    png([[r << 2 for r in g] for g in f4], os.path.join(out, 'font4.png'))
    png(up + lo, os.path.join(out, 'petscii.png'))
    print('font6.bin, font4.bin: 256 x 7 bytes; petscii.bin: 2 x 128 x 7')
