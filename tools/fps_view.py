# First-person view toggle (as the PC port, which also turns k_wiiDisableFirstPersonAssets off).
#  - k_wiiDisableFirstPersonAssets (global 0x80749D4C, from data/common/constants) is 1 on the Wii, which
#    leaves out the first-person arms and gun: its three readers (0x800E1D5C, 0x800E1DD0, 0x8021EF50:
#    lwz r0) read 0 instead (li r0, 0).
#  - The player update asks the input mapper for "toggleFirstThirdPerson" at 0x8016D498 (no Wii rule
#    binds it). FPSCHK answers it: when the byte FPSREQ (0x80539C8C) is set (by the controller code on a
#    long press), it clears it and switches the view itself with SetViewMode (0x8012A5E4(r30, r31, mode,
#    0xC)): view mode ([prop+0x24C]+4) 6 = first person -> 7 (third person), anything else -> 6. It
#    returns 0 so the game's own mode cycle (0x8012A6D8) does not run.
FPSREQ=0x80539c8c; FPSCHK=0x80539a50; FPSBODY=0x804f0600
for a_ in (0x800e1d5c,0x800e1dd0,0x8021ef50):
    w=struct.unpack('>I',data[fo(a_):fo(a_)+4])[0]; assert w&0xffe0ffff==0x80009d4c, hex(w)   # lwz r0, -0x62B4(rX)
    put(a_,[li(0,0)])
for a_ in (FPSCHK,FPSBODY): assert struct.unpack('>I',data[fo(a_):fo(a_)+4])[0]>>16==0x9421, hex(a_)  # unreferenced runs
data[fo(FPSREQ):fo(FPSREQ)+4]=bytes(4)
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
# Long press: hold the action button ~1 s (FPSHOLD game frames): X on the Classic Controller (classic hold
# saved at 0x800057D2, bit 0x0008, while the CLASSIC flag 0x80005D10 is set), D-pad down on the Wiimote
# (KPAD channel 0 sample hold at 0x80A43520, bit 0x0004). The counter byte FPSCNT (0x80539C8D) fires
# once per hold. Runs in FPSHLD (unreferenced runs 0x80416A8C..0x80416ADB, then 0x804166F4..).
FPSCNT=0x80539c8d; FPSHLD=0x80416a8c; FPSHOLD=30
assert struct.unpack('>I',data[fo(FPSHLD):fo(FPSHLD)+4])[0]>>16==0x9421
def cmpwi_cr(cr,ra,imm): return (11<<26)|(cr<<23)|(ra<<16)|(imm&0xffff)
fc=Asm(FPSCHK); fc.labels.update({'query':0x800fd568,'body':FPSBODY,'hold':FPSHLD})
fc.e(lis(12,0x8054)); fc.e(lbz(11,FPSREQ-0x80540000,12)); fc.e(cmpwi(11,0)); fc.br(beq,'h')
fc.e(li(11,0)); fc.e(stb(11,FPSREQ-0x80540000,12)); fc.br(b,'body')
fc.L('h'); fc.br(b,'hold')
fc.L('rel'); fc.e(li(10,0)); fc.e(stb(10,FPSCNT-0x80540000,12))
fc.L('orig'); fc.br(b,'query')
put(FPSCHK,fc.done()); assert fc.pc<=0x80539a7c, hex(fc.pc)
assert struct.unpack('>I',data[fo(0x804166f4):fo(0x804166f4)+4])[0]>>16==0x9421   # unreferenced run 0x804166F4..0x80416743
# Classic Controller (2026-12-06, Milan's request): a plain press of D-pad left or right (no long press),
# infantry only (console context byte 0x800057E0 == 0, see console_ctl.py), and not while the hero offer
# is on screen (its hook sets OFFER 0x80005421 every frame; left/right accept/decline it then).
fh=Multi([(FPSHLD,0x80416adc),(0x804166f4,0x80416744)])                       # Multi: see minimap_disc.py
fh.e(lis(12,0x8000)); fh.e(lbz(11,0x5d10,12)); fh.e(cmpwi(11,0)); fh.br(bne,'cl')  # Classic Controller?
fh.e(lis(11,0x80a4)); fh.e(lwz(11,0x3520,11)); fh.e(andi_(11,11,0x0004))        # Wiimote D-pad down, long press
fh.e(li(9,FPSHOLD)); fh.br(b,'test')
fh.L('cl'); fh.e(li(9,1)); fh.e(li(11,0))
fh.e(lbz(10,0x5421,12)); fh.e(cmpwi(10,0)); fh.br(beq,'nooff'); fh.e(addi(10,10,-1)); fh.e(stb(10,0x5421,12)); fh.br(b,'test')
fh.L('nooff'); fh.e(lbz(10,0x57e0,12)); fh.e(cmpwi(10,0)); fh.br(bne,'test')
fh.e(lhz(11,0x57d2,12)); fh.e(andi_(11,11,0x8002))                             # Classic D-pad left / right
fh.L('test'); fh.e(cmpwi(11,0)); fh.e(lis(12,0x8054)); fh.e(lbz(10,FPSCNT-0x80540000,12)); fh.br(beq,'r')
fh.e(cmplw(10,9)); fh.br(bge,'o'); fh.e(addi(10,10,1)); fh.e(stb(10,FPSCNT-0x80540000,12))
fh.e(cmplw(10,9)); fh.br(bne,'o'); fh.br(b,'body')
fh.L('o'); fh.br(b,'orig')
fh.L('r'); fh.br(b,'rel')
words,_=fh.place({'body':FPSBODY,'rel':fc.labels['rel'],'orig':fc.labels['orig']})
for a_,w_ in words: put(a_,[w_])
fb=Asm(FPSBODY); fb.labels.update({'getprop':0x80042eb0,'setview':0x8012a5e4})
fb.e(stwu_(1,-0x10,1)); fb.e(mflr(0)); fb.e(stw(0,0x14,1))
fb.e(mr(3,30)); fb.e(mr(4,31)); fb.br(b,'getprop',1); fb.e(cmpwi(3,0)); fb.br(beq,'done')
fb.e(lwz(3,0x24c,3)); fb.e(lwz(0,4,3)); fb.e(li(5,6)); fb.e(cmpwi(0,6)); fb.br(bne,'set'); fb.e(li(5,7))
fb.L('set'); fb.e(mr(3,30)); fb.e(mr(4,31)); fb.e(li(6,0xc)); fb.br(b,'setview',1)
fb.L('done'); fb.e(lwz(0,0x14,1)); fb.e(mtlr(0)); fb.e(addi(1,1,0x10)); fb.e(li(3,0)); fb.e(blr())
put(FPSBODY,fb.done()); assert fb.pc<=0x804f065c, hex(fb.pc)
assert struct.unpack('>I',data[fo(0x8016d498):fo(0x8016d498)+4])[0]==b(0x8016d498,0x800fd568,1)
put(0x8016d498,[b(0x8016d498,FPSCHK,1)])
print('fps view: FPSCHK',hex(FPSCHK),'body',hex(FPSBODY),'..',hex(fb.pc),'FPSREQ',hex(FPSREQ))
