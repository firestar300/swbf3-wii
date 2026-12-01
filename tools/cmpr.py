import struct,sys
from PIL import Image
def rgb565(c): return ((c>>11&31)*255//31,(c>>5&63)*255//63,(c&31)*255//31)
def decode(b,w,h):
    im=Image.new('RGBA',(w,h)); px=im.load(); o=0
    for ty in range(0,h,8):
        for tx in range(0,w,8):
            for sy in (0,4):
                for sx in (0,4):
                    c0,c1,idx=struct.unpack('>HHI',b[o:o+8]); o+=8
                    a,bb=rgb565(c0),rgb565(c1)
                    if c0>c1: pal=[a+(255,),bb+(255,),tuple((2*a[i]+bb[i])//3 for i in range(3))+(255,),tuple((a[i]+2*bb[i])//3 for i in range(3))+(255,)]
                    else: pal=[a+(255,),bb+(255,),tuple((a[i]+bb[i])//2 for i in range(3))+(255,),(0,0,0,0)]
                    for y in range(4):
                        for x in range(4):
                            k=(idx>>(30-2*(y*4+x)))&3
                            X,Y=tx+sx+x,ty+sy+y
                            if X<w and Y<h: px[X,Y]=pal[k]
    return im
if __name__=='__main__':
    import re
    L=[l for l in open('snaps/ctl2.log') if re.search(r' peek 919bd820 [0-9a-f]',l)][-1].split()
    b=bytes.fromhex(L[3]); im=decode(b,384,240); im.save(sys.argv[1])
    bg=Image.new('RGBA',im.size,(40,40,60,255)); bg.alpha_composite(im); bg.resize((768,480),Image.NEAREST).save(sys.argv[1].replace('.png','_view.png'))
