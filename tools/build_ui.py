import sys,struct; sys.path.insert(0, r'D:/Dolphin-x64/debug_tools')
from ppcasm import *; from dol import Dol
src=r'D:/Dolphin-x64/out/main_mem1.dol'; dst=r'D:/Dolphin-x64/out/main_ui.dol'
D=Dol(src); data=bytearray(D.d)
def fo(va):
    for v,f,sz,t in D.secs:
        if v<=va<v+sz: return f+va-v
    raise ValueError(hex(va))
def put(va,words):
    o=fo(va)
    for i,w in enumerate(words): struct.pack_into('>I',data,o+4*i,w)
CAVE=0x80005868; CAVE_END=0x80005d20; CNT=0x80005d2c; AIMK=0x80005d28; INGAME=0x8087e293; AIMK_VALUE=0x3F19999A; FLAG=0x80aae6d6
assert all(b==0 for b in data[fo(CAVE):fo(0x80005d34)])
# --- classic controller translation ---
MAP=[(0x0001,0x0008),(0x0002,0x0001),(0x4000,0x0004),(0x8000,0x0002),  # dpad
     (0x0010,0x0800),(0x0040,0x4000),(0x0008,0x0200),(0x0020,0x0100),  # A->A, B->C, X->1, Y->2
     (0x0004,0x0400),(0x0200,0x0400),(0x0080,0x2000),(0x2000,0x2000),  # ZR,R->B ; ZL,L->Z
     (0x0400,0x0010),(0x1000,0x1000),(0x0800,0x8000)]                  # + - home
a=Asm(CAVE)
a.e(stwx(3,18,16)); a.e(cmpwi(3,0)); a.br(ble,'cdone'); a.e(mtctr(3)); a.e(mr(5,21))
a.L('loop'); a.e(lbz(6,0x5c,5)); a.e(cmpwi(6,2)); a.br(bne,'next')
for k in (0,4,8):
    a.e(lwz(7,0x60+k,5)); a.e(lwz(8,k,5))
    for j,(cb,kb) in enumerate(MAP):
        lab=f's{k}_{j}'; a.e(andi_(9,7,cb)); a.br(beq,lab); a.e(ori(8,8,kb)); a.L(lab)
    a.e(stw(8,k,5))
a.e(lwz(7,0x6c,5)); a.e(lwz(8,0x70,5)); a.e(lwz(9,0x74,5)); a.e(lwz(10,0x78,5))
a.e(stw(7,0x60,5)); a.e(stw(8,0x64,5))
# right stick -> pointer when |x| or |y| > 0.15
a.e(lis(12,0x3e19)); a.e(ori(12,12,0x999a))
a.e(0x5400007e|(9<<21)|(11<<16))   # rlwinm r11,r9,0,1,31  (abs bits)
a.e((31<<26)|(0<<23)|(11<<16)|(12<<11)|(32<<1))  # cmplw r11,r12
a.br(bgt,'aim')
a.e(0x5400007e|(10<<21)|(11<<16))  # rlwinm r11,r10,0,1,31
a.e((31<<26)|(0<<23)|(11<<16)|(12<<11)|(32<<1))  # cmplw r11,r12
a.br(ble,'noaim')
a.L('aim')
# only in gameplay: byte at INGAME is 1 while the player controls the avatar, 0 in pause/menus
a.e(lis(12,hi(INGAME))); a.e(lbz(11,lo(INGAME)-(0x10000 if lo(INGAME)&0x8000 else 0),12)); a.e(cmpwi(11,0)); a.br(beq,'noaim')
# pos = K * v * |v| (gentler near the centre); y is inverted. K is a float at AIMK.
a.e(lis(12,hi(AIMK))); a.e(lfs(3,lo(AIMK)-(0x10000 if lo(AIMK)&0x8000 else 0),12))
a.e(lfs(1,0x74,5)); a.e(fabs(2,1)); a.e(fmuls(1,1,2)); a.e(fmuls(1,1,3)); a.e(stfs(1,0x20,5))
a.e(lfs(1,0x78,5)); a.e(fabs(2,1)); a.e(fmuls(1,1,2)); a.e(fmuls(1,1,3)); a.e(fneg(1,1)); a.e(stfs(1,0x24,5))
a.e(li(11,2)); a.e(stb(11,0x5e,5))
a.L('noaim'); a.e(li(11,0))
for off in (0x68,0x6c,0x70,0x74,0x78,0x7c,0x80): a.e(stw(11,off,5))
a.e(li(6,1)); a.e(stb(6,0x5c,5))
a.L('next'); a.e(addi(5,5,0x84)); a.br(bdnz,'loop')
a.L('cdone'); a.e(blr())
TOG=a.pc
a.e(lwz(5,0,18)); a.e(cmpwi(5,0)); a.br(ble,'tout')
a.e(lwz(4,0,19)); a.e(andi_(4,4,0x0100))
a.e(lis(6,hi(CNT))); a.e(lwz(7,lo(CNT)-(0x10000 if lo(CNT)&0x8000 else 0),6))
a.br(bne,'press'); a.e(li(7,0)); a.br(b,'store')
a.L('press'); a.e(addi(7,7,1)); a.e(cmpwi(7,60)); a.br(bne,'store')
a.e(lis(11,hi(FLAG))); a.e(lbz(8,lo(FLAG),11)); a.e(xori(8,8,1)); a.e(stb(8,lo(FLAG),11))
a.L('store'); a.e(stw(7,lo(CNT),6))
a.L('tout'); a.e(lbz(0,-0x7e18,13)); a.e(blr())
code=a.done(); assert a.pc<=CAVE_END, hex(a.pc)
put(CAVE,code)
put(AIMK,[AIMK_VALUE])
# hooks
assert struct.unpack('>I',data[fo(0x80468360):fo(0x80468360)+4])[0]==0x7c72812e
assert struct.unpack('>I',data[fo(0x8046838c):fo(0x8046838c)+4])[0]==0x880d81e8
put(0x80468360,[b(0x80468360,CAVE,1)]); put(0x8046838c,[b(0x8046838c,TOG,1)])
# [ART] warnings only when debug overlay is on
assert struct.unpack('>I',data[fo(0x803e5db0):fo(0x803e5db0)+4])[0]==0x801f03a8
put(0x803e5db0,[0x880d8056])
# overlay off by default
assert data[fo(FLAG)]==1; data[fo(FLAG)]=0
open(dst,'wb').write(data); print('cave end',hex(a.pc),'toggle at',hex(TOG))
