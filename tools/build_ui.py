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
CAVE=0x80005868; CAVE_END=0x80005d00; CNT=0x80005d2c; AIMK=0x80005d28; VPSUB=0x80004238; AIMSUB=0x80004468; VPX=0x80004f00; TX=0x80004f14; TY=0x80004f18; USED=0x80004f1c; USED2=0x80004f1d; TURNK=0x80004f20; VPY=0x80004f04; TMR=0x80004f08; VSPD=0x80004f0c; VONE=0x80004f10; INGAME=0x8087e293; SX=0x80005d00; SY=0x80005d04; ALPHA=0x80005d08; PREVDIR=0x80005d0c; CLASSIC=0x80005d10; AIMK_VALUE=0x3F19999A; FLAG=0x80aae6d6
assert all(b==0 for b in data[fo(CAVE):fo(0x80005d34)])
# --- classic controller translation ---
MAP=[(0x0001,0x0008),(0x0002,0x0001),(0x4000,0x0004),(0x8000,0x0002),  # dpad
     (0x0010,0x0800),(0x0040,0x0400),(0x0008,0x0200),(0x0020,0x0100),  # A->A, B->B, X->1, Y->2
     (0x0004,0x0400),(0x0200,0x0400),(0x0080,0x2000),(0x2000,0x4000),  # ZR,R->B ; ZL->Z ; L->C
     (0x0400,0x0010),(0x1000,0x1000),(0x0800,0x8000)]                  # + - home
def L16(x): return lo(x)-(0x10000 if lo(x)&0x8000 else 0)
a=Asm(CAVE)
a.e(stwx(3,18,16))
# remember whether channel 0 currently uses a Classic Controller (for hiding the menu cursor)
a.e(cmpwi(20,0)); a.br(bne,'noflag'); a.e(cmpwi(3,0)); a.br(ble,'noflag')
a.e(lbz(6,0x5c,21)); a.e(li(7,0)); a.e(cmpwi(6,2)); a.br(bne,'setflag'); a.e(li(7,1))
a.L('setflag'); a.e(lis(12,0x8000)); a.e(stb(7,L16(CLASSIC),12))
# telemetry (chan 0, raw KPAD data before translation): dev_type<<24 | n<<16 | classic hold ; lstick x ; lstick y
a.e(lhz(7,0x62,21)); a.e(rlwimi_(7,6,24,0,7)); a.e(rlwimi_(7,3,16,8,15)); a.e(stw(7,0x5d14,12))
a.e(lwz(7,0x6c,21)); a.e(stw(7,0x5d18,12)); a.e(lwz(7,0x70,21)); a.e(stw(7,0x5d1c,12))
a.L('noflag')
a.e(cmpwi(3,0)); a.br(ble,'cdone'); a.e(mtctr(3)); a.e(mr(5,21)); a.e(li(4,0))
a.L('loop'); a.e(lbz(6,0x5c,5)); a.e(cmpwi(6,2)); a.br(bne,'next')
for k in (0,4,8):
    a.e(lwz(7,0x60+k,5)); a.e(lwz(8,k,5))   # keep the Wiimote's own buttons, add the Classic Controller's
    for j,(cb,kb) in enumerate(MAP):
        lab=f's{k}_{j}'; a.e(andi_(9,7,cb)); a.br(beq,lab); a.e(ori(8,8,kb)); a.L(lab)
    a.e(stw(8,k,5))
# remember channel 0's Classic buttons and left stick for the console-style controls (console_ctl.py)
a.e(cmpwi(20,0)); a.br(bne,'nohold'); a.e(lis(12,0x8000)); a.e(lwz(7,0x60,5)); a.e(stw(7,0x57d0,12))
a.e(lwz(7,0x6c,5)); a.e(stw(7,0x57d4,12)); a.e(lwz(7,0x70,5)); a.e(stw(7,0x57d8,12)); a.L('nohold')
# left stick -> Nunchuk stick
a.e(lwz(7,0x6c,5)); a.e(lwz(8,0x70,5)); a.e(stw(7,0x60,5)); a.e(stw(8,0x64,5))
a.e(lis(12,0x8000))                                   # r12 = cave data base (0x8000xxxx)
a.e(lis(11,hi(INGAME))); a.e(lbz(6,L16(INGAME),11)); a.e(cmpwi(6,0)); a.br(beq,'menu')
# ---- gameplay: right stick drives the pointer, smoothed ----
a.br(b,'aimsub'); a.labels['aimsub']=AIMSUB
# ---- menus / pause: hide the pointer, left stick acts as the D-pad ----
a.L('menu')
a.e(li(11,0)); a.e(stw(11,0x60,5)); a.e(stw(11,0x64,5))
# menus: keep the (hidden) pointer VALID but parked in the top-left corner, over no menu item.
# With an invalid pointer the game keeps the last aimed position, and the item under it keeps stealing the focus.
# Right stick = virtual mouse in menus (for screens that only work with the pointer).
# While it moves (and for 3 s after), the pointer follows it, the cursor is shown and hovering works.
a.br(b,'vpsub'); a.labels['vpsub']=VPSUB
a.L('vp_done')
a.e(stw(11,L16(SX),12)); a.e(stw(11,L16(SY),12))
a.e(lis(9,0x3f00))                                   # 0.5 as raw bits
a.e(li(10,0))                                        # r10 = direction bits
for reg_,pos_,neg_ in ((7,0x2,0x1),(8,0x8,0x4)):     # x: RIGHT/LEFT, y: UP/DOWN
    lab=f'd{reg_}'
    a.e(clrlwi(11,reg_,1)); a.e(cmplw(11,9)); a.br(ble,lab)
    a.e(srwi(11,reg_,31)); a.e(cmpwi(11,0)); a.br(bne,lab+'n')
    a.e(ori(10,10,pos_)); a.br(b,lab)
    a.L(lab+'n'); a.e(ori(10,10,neg_))
    a.L(lab)
a.e(lwz(11,0,5)); a.e(or_(11,11,10)); a.e(stw(11,0,5))          # hold |= dirs
a.e(lwz(9,L16(PREVDIR),12)); a.e((31<<26)|(10<<21)|(8<<16)|(9<<11)|(60<<1))  # andc r8,r10,r9 (new presses)
a.e(lwz(11,4,5)); a.e(or_(11,11,8)); a.e(stw(11,4,5))           # trig |= new
a.e(cmpwi(4,0)); a.br(bne,'neutral'); a.e(stw(10,L16(PREVDIR),12)); a.e(li(4,1))
# ---- neutral motion data (no tilt from the Wiimote or the Nunchuk) ----
a.L('neutral')
a.e(li(11,0)); a.e(lis(9,0xbf80)); a.e(lis(10,0x3f80))
for off,r in ((0x0c,11),(0x10,9),(0x14,11),(0x18,10),(0x1c,11),(0x28,11),(0x2c,11),(0x30,11),(0x34,10),(0x38,11),
              (0x3c,11),(0x40,11),(0x44,11),(0x48,10),(0x4c,11),(0x50,11),(0x54,10),(0x58,11),
              (0x68,11),(0x6c,9),(0x70,11),(0x74,10),(0x78,11),(0x7c,11),(0x80,11)):
    a.e(stw(r,off,5))
a.e(li(6,1)); a.e(stb(6,0x5c,5))
a.L('next'); a.e(addi(5,5,0x84)); a.br(bdnz,'loop')
a.L('cdone'); a.e(cmpwi(20,0)); a.e(bnelr_()); a.e(lis(12,0x8000)); a.e(lwz(7,0,21)); a.e(stw(7,0x5d20,12)); a.e(blr())
code=a.done(); assert a.pc<=CAVE_END, hex(a.pc)
AIMSUB=0x80004468; g=Asm(AIMSUB)
# gameplay: right stick. Turn input for the pointer-steering code (fixed centre reticle) + smoothed pointer for other modes
g.e(cmpwi(4,0)); g.br(bne,'aimwrite')
g.e(lfs(3,L16(AIMK),12)); g.e(lfs(4,L16(ALPHA),12)); g.e(lfs(6,L16(TURNK),12))
g.e(lfs(1,0x74,5)); g.e(fabs(2,1)); g.e(fmuls(1,1,2)); g.e(fmuls(7,1,6)); g.e(stfs(7,L16(TX),12)); g.e(fmuls(1,1,3))
g.e(lfs(5,L16(SX),12)); g.e(fsubs(1,1,5)); g.e(fmadds(5,1,4,5)); g.e(stfs(5,L16(SX),12))
g.e(lfs(1,0x78,5)); g.e(fabs(2,1)); g.e(fmuls(1,1,2)); g.e(fneg(1,1)); g.e(fmuls(7,1,6)); g.e(stfs(7,L16(TY),12)); g.e(fmuls(1,1,3))
g.e(lfs(5,L16(SY),12)); g.e(fsubs(1,1,5)); g.e(fmadds(5,1,4,5)); g.e(stfs(5,L16(SY),12))
g.e(lbz(9,L16(USED),12)); g.e(stb(9,L16(USED2),12)); g.e(li(9,0)); g.e(stb(9,L16(USED),12))
g.e(li(4,1))
g.L('aimwrite')
g.e(lwz(9,L16(SX),12)); g.e(lwz(10,L16(SY),12))
g.e(lbz(11,L16(USED2),12)); g.e(cmpwi(11,0)); g.br(beq,'aw'); g.e(li(9,0)); g.e(li(10,0))
g.L('aw'); g.e(stw(9,0x20,5)); g.e(stw(10,0x24,5))
g.e(li(11,2)); g.e(stb(11,0x5e,5)); g.br(b,'neutral'); g.labels['neutral']=a.labels['neutral']
assert all(x==0 for x in data[fo(AIMSUB):fo(AIMSUB)+0xcc]); put(AIMSUB,g.done()); assert g.pc<=0x80004534, hex(g.pc)
# hook in the pointer->turn function (0x8016E99C): with a Classic Controller, the turn input comes from the right stick
TURNHOOK=0x80004380; h=Asm(TURNHOOK)
h.e(lis(12,0x8000)); h.e(lbz(11,L16(CLASSIC),12)); h.e(cmpwi(11,0)); h.br(beq,'out')
h.e(li(11,1)); h.e(stb(11,L16(USED),12))
h.e(lfs(0,L16(TX),12)); h.e(stfs(0,0,29)); h.e(lfs(0,L16(TY),12)); h.e(stfs(0,4,29))
h.L('out'); h.e(cmpwi(31,0)); h.e(blr())
assert all(x==0 for x in data[fo(TURNHOOK):fo(TURNHOOK)+0x40]); put(TURNHOOK,h.done())
assert struct.unpack('>I',data[fo(0x8016eb44):fo(0x8016eb44)+4])[0]==0x2c1f0000
put(0x8016eb44,[b(0x8016eb44,TURNHOOK,1)])
VPSUB=0x80004238; v=Asm(VPSUB)
v.e(cmpwi(4,0)); v.br(bne,'vp_apply')
v.e(lwz(9,L16(TMR),12))
v.e(lis(11,0x3e4d))
v.e(lwz(10,0x74,5)); v.e(clrlwi(10,10,1)); v.e(cmplw(10,11)); v.br(bgt,'vp_move')
v.e(lwz(10,0x78,5)); v.e(clrlwi(10,10,1)); v.e(cmplw(10,11)); v.br(bgt,'vp_move')
v.e(cmpwi(9,0)); v.br(ble,'vp_apply'); v.e(addi(9,9,-1)); v.e(stw(9,L16(TMR),12)); v.br(b,'vp_apply')
v.L('vp_move'); v.e(li(9,180)); v.e(stw(9,L16(TMR),12))
v.e(lfs(5,L16(VSPD),12)); v.e(lfs(0,L16(VONE),12)); v.e(fneg(6,0))
for k,(src,neg) in enumerate(((0x74,False),(0x78,True))):
    var=VPX if k==0 else VPY
    v.e(lfs(3,src,5))
    if neg: v.e(fneg(3,3))
    v.e(lfs(1,L16(var),12)); v.e(fmadds(1,3,5,1))
    v.e(fcmpu(0,1,0)); v.br(ble,f'c{k}a'); v.e(fmr(1,0)); v.L(f'c{k}a')
    v.e(fcmpu(0,1,6)); v.br(bge,f'c{k}b'); v.e(fmr(1,6)); v.L(f'c{k}b')
    v.e(stfs(1,L16(var),12))
v.L('vp_apply')
v.e(lwz(9,L16(TMR),12)); v.e(cmpwi(9,0)); v.br(beq,'vp_corner')
v.e(lwz(10,L16(VPX),12)); v.e(stw(10,0x20,5)); v.e(lwz(10,L16(VPY),12)); v.e(stw(10,0x24,5))
v.e(li(10,2)); v.e(stb(10,0x5e,5)); v.e(li(10,0)); v.e(stb(10,L16(CLASSIC),12)); v.br(b,'vp_done')
v.L('vp_corner')
v.e(li(9,2)); v.e(stb(9,0x5e,5)); v.e(lis(9,0xbf73)); v.e(ori(9,9,0x3333)); v.e(stw(9,0x20,5)); v.e(stw(9,0x24,5))
v.br(b,'back'); v.labels['back']=a.labels['vp_done']; v.labels['vp_done']=a.labels['vp_done']
assert all(x==0 for x in data[fo(VPSUB):fo(VPSUB)+0xfc]); put(VPSUB,v.done()); assert v.pc<=0x80004334, hex(v.pc)
TOG=0x80004de0; t=Asm(TOG)
t.e(lwz(5,0,18)); t.e(cmpwi(5,0)); t.br(ble,'tout')
t.e(lwz(4,0,19)); t.e(andi_(4,4,0x0100))
t.e(lis(6,hi(CNT))); t.e(lwz(7,lo(CNT)-(0x10000 if lo(CNT)&0x8000 else 0),6))
t.br(bne,'press'); t.e(li(7,0)); t.br(b,'store')
t.L('press'); t.e(addi(7,7,1)); t.e(cmpwi(7,60)); t.br(bne,'store')
t.e(lis(11,hi(FLAG))); t.e(lbz(8,lo(FLAG),11)); t.e(xori(8,8,1)); t.e(stb(8,lo(FLAG),11))
t.L('store'); t.e(stw(7,lo(CNT),6))
t.L('tout'); t.br(b,'tele'); t.labels['tele']=0x80004e68
assert all(x==0 for x in data[fo(TOG):fo(TOG)+0x50])
put(TOG,t.done()); assert t.pc<=0x80004e34, hex(t.pc)
# telemetry formatter: 4 words at 0x80005D14.. -> hex text at 0x80004F68 (shown instead of the build revision in the debug overlay)
TELE=0x80004e68; e=Asm(TELE)
e.e(lis(12,0x8000)); e.e(addi(11,12,0x4f68-1)); e.e(addi(10,12,0x5d14-4)); e.e(li(9,4))
e.L('outer'); e.e(lwzu_(8,4,10)); e.e(li(7,8)); e.e(mtctr(7))
e.L('inner'); e.e(rlwinm_(7,8,4,28,31)); e.e(rlwinm_(8,8,4,0,31)); e.e(cmpwi(7,10)); e.br(blt,'dig'); e.e(addi(7,7,7)); e.L('dig'); e.e(addi(7,7,0x30)); e.e(stbu_(7,1,11)); e.br(bdnz,'inner')
e.e(li(7,0x20)); e.e(stbu_(7,1,11)); e.e(addi(9,9,-1)); e.e(cmpwi(9,0)); e.br(bne,'outer')
e.e(li(7,0)); e.e(stb(7,0,11)); e.e(lbz(0,-0x7e18,13)); e.e(blr())
assert all(x==0 for x in data[fo(TELE):fo(TELE)+0xcc]); put(TELE,e.done()); assert e.pc<=0x80004f34, hex(e.pc)
assert struct.unpack('>I',data[fo(0x80353c20):fo(0x80353c20)+4])[0]==0x3c808067 and struct.unpack('>I',data[fo(0x80353c3c):fo(0x80353c3c)+4])[0]==0x388406cc
put(0x80353c20,[lis(4,0x8000)]); put(0x80353c3c,[addi(4,4,0x4f68)])
# menu-cursor check, in another zero gap of text0 (0x80004D68..0x80004E33)
CURCHK=0x80004d68; c=Asm(CURCHK)
c.e(lis(12,0x8000)); c.e(lbz(0,L16(CLASSIC),12)); c.e(cmpwi(0,1)); c.e(beq(c.pc,c.pc+8)); c.e(cmpwi(29,3)); c.e(blr())
assert all(x==0 for x in data[fo(CURCHK):fo(CURCHK)+0x18])
put(CURCHK,c.done())
# GUI: leave pointer (hover) mode while the Classic Controller is in use
MOUSECHK=0x80004d80; m=Asm(MOUSECHK)
m.e(lbz(0,0x8b,28)); m.e(lis(12,0x8000)); m.e(lbz(12,L16(CLASSIC),12)); m.e(cmpwi(12,0)); m.e(beqlr_())
m.e(li(0,0)); m.e(stb(0,0x8b,28))
# park the GUI mouse position (normalised floats at 0x80841FC0) far off-screen so nothing stays hovered
m.e(blr())
assert all(x==0 for x in data[fo(MOUSECHK):fo(MOUSECHK)+0x30])
put(MOUSECHK,m.done())
# entry check at 0x8025b5c0: report "already in pointer mode" (r0=1) so the GUI never re-enters it
MOUSECHK2=MOUSECHK+0x40; m2=Asm(MOUSECHK2)
m2.e(lbz(0,0x8b,28)); m2.e(lis(12,0x8000)); m2.e(lbz(12,L16(CLASSIC),12)); m2.e(cmpwi(12,0)); m2.e(beqlr_()); m2.e(li(0,1)); m2.e(blr())
assert all(x==0 for x in data[fo(MOUSECHK2):fo(MOUSECHK2)+0x1c])
put(MOUSECHK2,m2.done())
for va_,tgt in ((0x8025b5c0,MOUSECHK2),(0x8025b698,MOUSECHK)):
    assert struct.unpack('>I',data[fo(va_):fo(va_)+4])[0]==0x881c008b
    put(va_,[b(va_,tgt,1)])
put(CAVE,code)
put(AIMK,[AIMK_VALUE]); put(VSPD,[0x3cf5c28f]); put(VONE,[0x3f800000]); put(TURNK,[0x3f800000]); put(ALPHA,[0x3EB33333])
# hooks
assert struct.unpack('>I',data[fo(0x80468360):fo(0x80468360)+4])[0]==0x7c72812e
assert struct.unpack('>I',data[fo(0x8046838c):fo(0x8046838c)+4])[0]==0x880d81e8
assert struct.unpack('>I',data[fo(0x8028cdcc):fo(0x8028cdcc)+4])[0]==0x2c1d0003
put(0x8028cdcc,[b(0x8028cdcc,CURCHK,1)])
put(0x80468360,[b(0x80468360,CAVE,1)]); put(0x8046838c,[b(0x8046838c,TOG,1)])
# [ART] warnings only when debug overlay is on
assert struct.unpack('>I',data[fo(0x803e5db0):fo(0x803e5db0)+4])[0]==0x801f03a8
put(0x803e5db0,[0x880d8056])
# overlay off by default
assert data[fo(FLAG)]==1; data[fo(FLAG)]=0
# Crash fix (Heroes vs Villains): CInSpaceSpawnMgr picks a spawn object at random; 0x801e028c can return NULL
# and the caller at 0x8009BAE8 uses it without a check (the other caller, 0x800A0CE0, checks). Return 0 ("no spawn").
SPAWNFIX=0x80004518; sf=Asm(SPAWNFIX)
sf.e(mr(27,3)); sf.e(cmpwi(3,0)); sf.br(bne,'ok'); sf.e(li(3,0)); sf.br(b,'out'); sf.L('ok'); sf.br(b,'back')
sf.labels['out']=0x8009bffc; sf.labels['back']=0x8009baf0
assert all(x==0 for x in data[fo(SPAWNFIX):fo(SPAWNFIX)+0x18])
assert struct.unpack('>I',data[fo(0x8009baec):fo(0x8009baec)+4])[0]==0x7c7b1b78
put(SPAWNFIX,sf.done()); assert sf.pc<=0x80004534
put(0x8009baec,[b(0x8009baec,SPAWNFIX)])
# Heroes with a Classic Controller: soldier camera + controls instead of the automatic follow camera
# (as the PC port's hero_soldier_camera). 0x8006B460 tells whether a prop uses the hero (melee) camera;
# return 0 for the player-side callers while channel 0 uses a Classic Controller.
HEROCAM=0x80004568; PPROP=0x80004f24; hc=Asm(HEROCAM)
hc.e(lis(12,0x8000)); hc.e(lbz(11,L16(CLASSIC),12)); hc.e(cmpwi(11,0)); hc.br(beq,'orig')
# the player-controls call site (0x80151908) passes the human player's prop: remember it
hc.e(mflr(11)); hc.e(lis(10,0x8015)); hc.e(ori(10,10,0x1908)); hc.e(cmplw(11,10)); hc.br(bne,'chk')
hc.e(stw(3,L16(PPROP),12)); hc.br(b,'zero')
hc.L('chk'); hc.e(lwz(10,L16(PPROP),12)); hc.e(cmplw(3,10)); hc.br(beq,'zero')
hc.br(b,'orig')
hc.L('zero'); hc.e(li(3,0)); hc.e(blr())
hc.L('orig'); hc.e(0x9421fff0); hc.br(b,'cont'); hc.labels['cont']=0x8006b464
assert all(x==0 for x in data[fo(HEROCAM):fo(HEROCAM)+0xcc]) and all(x==0 for x in data[fo(PPROP):fo(PPROP)+4])
put(HEROCAM,hc.done()); assert hc.pc<=0x80004634, hex(hc.pc)
assert struct.unpack('>I',data[fo(0x8006b460):fo(0x8006b460)+4])[0]==0x9421fff0
put(0x8006b460,[b(0x8006b460,HEROCAM)])
exec(open(r'D:/Dolphin-x64/debug_tools/console_ctl.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/hero_offer.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/glyphs.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/minimap.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/fps_view.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/npccap.py').read())
exec(open(r'D:/Dolphin-x64/debug_tools/video.py').read())
open(dst,'wb').write(data); print('cave end',hex(a.pc),'toggle at',hex(TOG))
