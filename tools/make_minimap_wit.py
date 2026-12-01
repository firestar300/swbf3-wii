# Make smaller loose copies of the big minimap pictures for the Wii (MEM2 is tight: a 1024x1024 map is
# 512 KB, the Death Star's two 2048x2048 maps 4 MB). Every misctex/hud/*minimap*.wit larger than
# 512 px is scaled down to fit 512x512 (128 KB) and written as <name>_wii.wit next to the game's
# textures, as a loose file; the minimapsets parser (minimap_sets.py) loads <name>_wii first.
# usage: python make_minimap_wit.py <folder with the original .wit files> <output folder>
import os, struct, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cmpr import decode
MAX = 512
def to565(c): return ((c[0]*31+127)//255)<<11 | ((c[1]*63+127)//255)<<5 | ((c[2]*31+127)//255)
def from565(v): return ((v>>11&31)*255//31, (v>>5&63)*255//63, (v&31)*255//31)
def enc(px):
    # end points: the two pixels furthest apart along the block's main axis (approximated by luma)
    lum = [p[0]*3+p[1]*6+p[2] for p in px]
    c0, c1 = to565(px[lum.index(max(lum))]), to565(px[lum.index(min(lum))])
    if c0 == c1:
        if c0 > 0: c1 = c0-1
        else: c0 = 1
    if c0 < c1: c0, c1 = c1, c0
    a, b = from565(c0), from565(c1)
    pal = [a, b, tuple((2*a[i]+b[i])//3 for i in range(3)), tuple((a[i]+2*b[i])//3 for i in range(3))]
    idx = 0
    for p in px:
        k = min(range(4), key=lambda j: (p[0]-pal[j][0])**2+(p[1]-pal[j][1])**2+(p[2]-pal[j][2])**2)
        idx = (idx << 2) | k
    return struct.pack('>HHI', c0, c1, idx)
def encode(img):
    w, h = img.size; px = img.load(); out = bytearray()
    for ty in range(0, h, 8):
        for tx in range(0, w, 8):
            for sy in (0, 4):
                for sx in (0, 4):
                    out += enc([px[tx+sx+x, ty+sy+y][:3] for y in range(4) for x in range(4)])
    return bytes(out)
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
for f in sorted(os.listdir(src)):
    if 'minimap' not in f or not f.endswith('.wit') or f.endswith('_wii.wit'): continue
    d = open(os.path.join(src, f), 'rb').read()
    w, h = struct.unpack('>II', d[:8])
    if len(d) != 0x20 + w*h//2:
        print('skip (not CMPR?)', f, w, h, len(d)); continue
    if max(w, h) <= MAX: continue
    s = MAX / max(w, h); nw, nh = max(8, int(w*s)), max(8, int(h*s))
    img = decode(d[0x20:], w, h).convert('RGB').resize((nw, nh), Image.LANCZOS)
    hdr = bytearray(d[:0x20]); struct.pack_into('>II', hdr, 0, nw, nh)
    out = bytes(hdr) + encode(img)
    open(os.path.join(dst, f[:-4]+'_wii.wit'), 'wb').write(out)
    print(f, f'{w}x{h} -> {nw}x{nh}', len(d), '->', len(out))
