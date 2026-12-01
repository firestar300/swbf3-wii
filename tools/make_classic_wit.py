# Build padbuttons_classic.wit: the game's padbuttons texture with the Classic Controller icons in 8 cells.
import re,struct
from PIL import Image
LOG=r'D:/Dolphin-x64/debug_tools/snaps/ctl2.log'
def peek(addr):
    L=[l for l in open(LOG) if re.search(rf' peek {addr} [0-9a-f]',l)][-1].split(); return bytes.fromhex(L[3])
hdr=peek('919bd800')[:0x20]; colw=bytearray(peek('919bd820')); alw=bytearray(peek('919c8c20'))
assert len(colw)==0xb400 and len(alw)==0xb400
open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_wii.wit','wb').write(hdr+colw+alw)
W,H=384,240
col=Image.open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic.png').convert('RGB')
al=Image.open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic_alpha.png').convert('L')
CELLS=[(0,2),(1,2),(2,2),(3,2),(4,1),(5,1),(4,2),(5,2)]
def to565(c): return ((c[0]*31+127)//255)<<11 | ((c[1]*63+127)//255)<<5 | ((c[2]*31+127)//255)
def from565(v): return ((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31)
def enc(px):
    lum=[p[0]*3+p[1]*6+p[2] for p in px]
    hi=px[lum.index(max(lum))]; lo=px[lum.index(min(lum))]
    c0,c1=to565(hi),to565(lo)
    if c0==c1:
        if c0>0: c1=c0-1
        else: c0=1
    if c0<c1: c0,c1=c1,c0
    a,b=from565(c0),from565(c1)
    pal=[a,b,tuple((2*a[i]+b[i])//3 for i in range(3)),tuple((a[i]+2*b[i])//3 for i in range(3))]
    idx=0
    for p in px:
        k=min(range(4),key=lambda j:sum((p[i]-pal[j][i])**2 for i in range(3)))
        idx=(idx<<2)|k
    return struct.pack('>HHI',c0,c1,idx)
def put(buf,img,bx,by):
    px=[img.getpixel((bx*4+x,by*4+y)) for y in range(4) for x in range(4)]
    tx,ty,sub=bx//2,by//2,(bx%2)+2*(by%2)
    o=((ty*(W//8)+tx)*4+sub)*8
    buf[o:o+8]=enc(px)
alrgb=Image.merge('RGB',(al,al,al))
for cx,cy in CELLS:
    for by in range(cy*15,cy*15+15):
        for bx in range(cx*16,cx*16+16):
            put(colw,col,bx,by); put(alw,alrgb,bx,by)
out=hdr+colw+alw
import os
d=r'D:/Dolphin-x64/BF3/DATA/files/assets/bf/tex_wi_v2/misctex/buttons'; os.makedirs(d,exist_ok=True)
open(d+'/padbuttons_classic.wit','wb').write(out)
open(r'D:/Dolphin-x64/bf3-wii-port/docs/ref/padbuttons_classic.wit','wb').write(out)
print('wrote',len(out))
