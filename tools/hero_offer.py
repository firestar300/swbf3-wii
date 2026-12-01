# Hero offer with a Classic Controller: D-pad left accepts, D-pad right declines (as the PC port).
# 0x801410A4 asks whether the player accepted the offer (byte mgr+0x757+player); we hook its load.
def sth_(rs,off,ra): return (44<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def andc_(ra,rs,rb): return (31<<26)|(rs<<21)|(ra<<16)|(rb<<11)|(60<<1)
def add_(rt,ra,rb): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(266<<1)
HO=0x80004968; HOLD2=0x800057d2; PREV=0x800057dc
assert all(x==0 for x in data[fo(HO):fo(HO)+0xcc]) and all(x==0 for x in data[fo(PREV):fo(PREV)+4])
ho=Asm(HO)
ho.e(mr(11,0))                      # r11 = player index
ho.e(lbz(0,0x757,3))                # original instruction
ho.e(lis(12,0x8000)); ho.e(lbz(10,L16(CLASSIC),12)); ho.e(cmpwi(10,0)); ho.e(beqlr_())
ho.e(lhz(10,L16(HOLD2),12)); ho.e(lhz(9,L16(PREV),12)); ho.e(sth_(10,L16(PREV),12))
ho.e(andc_(9,10,9))                 # r9 = new presses
ho.e(andi_(10,9,0x0002)); ho.br(beq,'nodec')   # classic LEFT -> accept
ho.e(li(0,1)); ho.e(blr())
ho.L('nodec'); ho.e(andi_(10,9,0x8000)); ho.e(beqlr_())   # classic RIGHT -> decline (countdown to 0)
ho.e(rlwinm_(10,11,2,0,29)); ho.e(add_(10,10,31)); ho.e(li(9,0)); ho.e(stw(9,0x704,10)); ho.e(blr())
put(HO,ho.done()); assert ho.pc<=HO+0xcc
assert struct.unpack('>I',data[fo(0x801410e8):fo(0x801410e8)+4])[0]==0x88030757
put(0x801410e8,[b(0x801410e8,HO,1)])
print('hero offer hook',hex(ho.pc))
