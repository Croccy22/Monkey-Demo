import numpy as np
from PIL import Image
def samrgb(c):
    # SAM CLUT byte: b0 blue lo, b1 red lo, b2 green lo, b3 bright, b4 blue hi, b5 red hi, b6 green hi
    br=(c>>3)&1
    b=((c>>4)&1)*2+(c&1); r=((c>>5)&1)*2+((c>>1)&1); g=((c>>6)&1)*2+((c>>2)&1)
    f=lambda v: min(255, v*73+br*36)
    return (f(r),f(g),f(b))
def render(data,w,h,clut,name,scale=2):
    a=np.frombuffer(bytes(data[:w*h//2]),np.uint8)
    pix=np.stack([a>>4,a&15],1).reshape(h,w)
    pal=np.array([samrgb(c) for c in clut],np.uint8)
    Image.fromarray(pal[pix]).resize((w*scale,h*scale),Image.NEAREST).save(name)
