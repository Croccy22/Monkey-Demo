import numpy as np
def W(c,o): return c[o]|c[o+1]<<8
def S(c,o): return (W(c,o)^0x8000)-0x8000
def costume(c):
    nanim=c[6]; pal=list(c[8:24]); p=24
    limbs=[W(c,p+2+2*i) for i in range(16)]
    anims=[W(c,p+34+2*i) for i in range(nanim+1)]
    return dict(nanim=nanim,pal=pal,animcmds=W(c,p),limbs=limbs,anims=anims)
def picture(c,q):
    w,h=W(c,q),W(c,q+2); rx,ry,mx,my=S(c,q+4),S(c,q+6),S(c,q+8),S(c,q+10)
    img=np.zeros((h,w),np.uint8); src=q+12; x=y=0; total=w*h; n=0
    while n<total:
        b=c[src]; src+=1; col=b>>4; rep=b&15
        if rep==0: rep=c[src]; src+=1
        for _ in range(rep):
            if n>=total: break
            img[y,x]=col; y+=1; n+=1
            if y==h: y=0; x+=1
    return dict(w=w,h=h,rx=rx,ry=ry,mx=mx,my=my,img=img,end=src)
def limb_pics(c,info,limb):
    lo=info['limbs'][limb]
    ends=sorted(set([v for v in info['limbs'] if v>lo]+[info['animcmds'] if info['animcmds']>lo else 10**9]))
    hi=min([v for v in ends if v>lo] or [lo])
    return [W(c,lo+2*i) for i in range((hi-lo)//2)]
def anim(c,info,a):
    off=info['anims'][a]
    if not off: return None
    mask=W(c,off); p=off+2; res={}
    for limb in range(16):
        if mask & (0x8000>>limb):
            j=W(c,p); p+=2
            if j==0xFFFF: res[limb]=None; continue
            ext=c[p]; p+=1
            n=(ext&0x7f)+1
            res[limb]=[c[info['animcmds']+j+k] for k in range(n)]
    return res


# ---------------------------------------------------------------- MI1.DAT ("MI4S"): the directory
# Header 0x18 bytes, then tables of 6-byte entries: offset (3 bytes LE) and size (3 bytes LE), 0 = absent.
ROOMS, COSTUMES, SOUNDS = 0x18, 0x720, 0xBD0


def L3(d, o):
    return d[o] | d[o + 1] << 8 | d[o + 2] << 16


def entry(d, table, i):
    o = table + 6 * i
    off, size = L3(d, o), L3(d, o + 3)
    return (off, size) if 0 < off < len(d) and size else (None, None)


def unlz(src, pos, outlen):
    """The SAM port's packer: 0x00-0x7F = that + 1 literal bytes; 0x80-0xFF = (that & 0x7F) + 3 bytes
    from 16-bit distance back (little endian)."""
    out = bytearray()
    while len(out) < outlen:
        t = src[pos]
        pos += 1
        if t < 0x80:
            out += src[pos:pos + t + 1]
            pos += t + 1
        else:
            dist = src[pos] | src[pos + 1] << 8
            pos += 2
            for _ in range((t & 0x7F) + 3):
                out.append(out[-dist])
    return bytes(out[:outlen])


def room(d, n):
    """Room n: width, height, the 16 SAM palette bytes, the 256 -> 16 colour map (for costumes), and the
    background as SAM mode 4 bytes (width / 2 a row)."""
    off, size = entry(d, ROOMS, n)
    r = d[off:off + size]
    w, h = W(r, 0), W(r, 2)
    res_len = W(r, 10)                      # the room's resource, after the 32-byte header
    pal = r[0x30:0x40]
    cmap = r[0x20 + res_len - 0x100:0x20 + res_len]
    img = unlz(r, 0x20 + res_len + 2, w * h // 2)
    return dict(w=w, h=h, pal=bytes(pal), cmap=bytes(cmap), img=img)


def costume_blob(d, n):
    off, size = entry(d, COSTUMES, n)
    return d[off:off + size]


def limb_picture(c, info, limb, idx):
    lo = info['limbs'][limb]
    q = W(c, lo + 2 * idx)
    return picture(c, q)


def compose(c, info, limbs, cmap):
    """limbs: {limb: picture index}. Returns (pixels, ox, oy): pixels a 2-D list of SAM colour indices
    (-1 = see-through), (ox, oy) where the actor's feet are in it."""
    pics = []
    for limb, idx in sorted(limbs.items()):
        p = limb_picture(c, info, limb, idx)
        pics.append(p)
    x0 = min(p['rx'] for p in pics)
    y0 = min(p['ry'] for p in pics)
    x1 = max(p['rx'] + p['w'] for p in pics)
    y1 = max(p['ry'] + p['h'] for p in pics)
    out = [[-1] * (x1 - x0) for _ in range(y1 - y0)]
    for p in pics:
        for y in range(p['h']):
            for x in range(p['w']):
                v = p['img'][y, x]
                if v:
                    out[p['ry'] - y0 + y][p['rx'] - x0 + x] = cmap[info['pal'][v]]
    return out, -x0, -y0


def actor_frames(c, cmap, walk=9, stand=5):
    """The walk cycle (facing right) and the standing frame, composed from the limbs (a limb whose walk
    command is 0x79, "as before", keeps its standing picture)."""
    info = costume(c)
    st = anim(c, info, stand)
    base = {l: v[0] for l, v in st.items() if v and v[0] < 0x79}
    wk = anim(c, info, walk)
    n = max(len(v) for v in wk.values() if v)
    frames = []
    for f in range(n):
        limbs = dict(base)
        for l, v in wk.items():
            if v and v[f % len(v)] < 0x79:
                limbs[l] = v[f % len(v)]
        frames.append(compose(c, info, limbs, cmap))
    return frames, compose(c, info, base, cmap)


# ---------------------------------------------------------------- a room's objects and z-plane
# After the room's 32-byte header and resource: one packed stream (the packer above; 0xFF ends it, though
# inside the background 0x80-0xFF are all copies) holding the background (w x h / 2), 85 bytes we don't use,
# the z-plane (w / 8 bytes a row, bit 7 the left pixel; 1 = in front of the actors) and more. Then, for
# objects 3 onwards of the resource's object table (16 bytes each at the resource's first word: id, x / 8,
# y / 8, w / 8, h, ...), a 2-byte length and a packed picture: 1 byte, then w x h / 2 pixel bytes, then a
# mask of w / 8 bytes a row (1 = the object's pixel).

def _unpack_to_ff(src, pos):
    out = bytearray()
    while True:
        t = src[pos]
        pos += 1
        if t == 0xFF:
            return bytes(out), pos
        if t < 0x80:
            out += src[pos:pos + t + 1]
            pos += t + 1
        else:
            dist = src[pos] | src[pos + 1] << 8
            pos += 2
            for _ in range((t & 0x7F) + 3):
                out.append(out[-dist])


def room_objects(d, n):
    """The room's z-plane and objects: dict(z=bytes, zw=bytes a row, objs=[dict(id, x, y, w, h, img, mask)])
    with img None for an object without a picture; img/mask as rows of pixel values / 0-1."""
    off, size = entry(d, ROOMS, n)
    r = d[off:off + size]
    w, h = W(r, 0), W(r, 2)
    res_len = W(r, 10)
    R = r[0x20:0x20 + res_len]
    # the first stream: 0x80-0xFF copy here too, so it ends where the copy's distance is 0
    pos, out = 0x20 + res_len + 2, bytearray()
    while True:
        t = r[pos]
        pos += 1
        if t < 0x80:
            out += r[pos:pos + t + 1]
            pos += t + 1
            continue
        dist = r[pos] | r[pos + 1] << 8
        if dist == 0:
            pos += 0          # this 0xFF ended it; the object list starts after it
            break
        pos += 2
        for _ in range((t & 0x7F) + 3):
            out.append(out[-dist])
    zw = w // 8
    z0 = w * h // 2 + 85
    z = bytes(out[z0:z0 + zw * h])
    tab = W(R, 0)
    nobj = r[4]
    objs = []
    for i in range(nobj):
        e = R[tab + 16 * i:tab + 16 * i + 16]
        objs.append(dict(id=e[0] | e[1] << 8, x=e[2] * 8, y=e[3] * 8, w=e[4] * 8, h=e[5], img=None, mask=None))
    for o in objs[2:]:
        L = r[pos] | r[pos + 1] << 8
        if L:
            b, q = _unpack_to_ff(r, pos + 2)
            assert q == pos + 2 + L, 'object %d' % o['id']
            ow, oh = o['w'], o['h']
            pix, mk = b[1:1 + ow * oh // 2], b[1 + ow * oh // 2:]
            o['img'] = [[(pix[y * ow // 2 + x // 2] >> (0 if x & 1 else 4)) & 15 for x in range(ow)] for y in range(oh)]
            o['mask'] = [[(mk[y * ow // 8 + x // 8] >> (7 - x % 8)) & 1 for x in range(ow)] for y in range(oh)]
        pos += 2 + L
    assert pos == size
    return dict(z=z, zw=zw, objs=objs)


def room_resource(d, n):
    """The room's resource (after its 32-byte header): word 0 the object table, word 1 the walk boxes ..."""
    off, size = entry(d, ROOMS, n)
    r = d[off:off + size]
    return r[0x20:0x20 + W(r, 10)]
