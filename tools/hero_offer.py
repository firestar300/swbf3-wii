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
ho.e(li(10,8)); ho.e(stb(10,L16(OFFER),12))   # offer on screen: D-pad left/right do not toggle the view (fps_view.py)
ho.e(lhz(10,L16(HOLD2),12)); ho.e(lhz(9,L16(PREV),12)); ho.e(sth_(10,L16(PREV),12))
ho.e(andc_(9,10,9))                 # r9 = new presses
ho.e(andi_(10,9,0x0002)); ho.br(beq,'nodec')   # classic LEFT -> accept
ho.e(li(0,1)); ho.e(blr())
ho.L('nodec'); ho.e(andi_(10,9,0x8000)); ho.e(beqlr_())   # classic RIGHT -> decline (countdown to 0)
HOD=0x80004a00; ho.labels['dec']=HOD; ho.br(b,'dec')
put(HO,ho.done()); assert ho.pc<=0x800049c0, hex(ho.pc)
assert all(x==0 for x in data[fo(HOD):fo(HOD)+0x14])
hd=Asm(HOD); hd.e(rlwinm_(10,11,2,0,29)); hd.e(add_(10,10,31)); hd.e(li(9,0)); hd.e(stw(9,0x704,10)); hd.e(blr())
put(HOD,hd.done())
assert struct.unpack('>I',data[fo(0x801410e8):fo(0x801410e8)+4])[0]==0x88030757
put(0x801410e8,[b(0x801410e8,HO,1)])
print('hero offer hook',hex(ho.pc))
# Hero offer prompt: the Wii text is " [holocronSwitcherOn] to accept %1"; that tag has no icon, so nothing shows.
# With a Classic Controller, use our own text with the D-pad icons (raw inputs digitalLeft / digitalRight).
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
HP=0x800049c0; HPS=0x80005e68
txt=b' [digitalLeft] to accept, [digitalRight] to decline (%1)\0'
assert len(txt)<=0x54 and all(x==0 for x in data[fo(HPS):fo(HPS)+len(txt)]) and all(x==0 for x in data[fo(HP):fo(HP)+0x40])
data[fo(HPS):fo(HPS)+len(txt)]=txt
hp=Asm(HP)
hp.e(mflr(0)); hp.e(stwu_(1,-0x10,1)); hp.e(stw(0,0x14,1))
hp.labels['getstr']=0x8006ba80; hp.br(b,'getstr',1)
hp.e(lis(12,0x8000)); hp.e(lbz(11,L16(CLASSIC),12)); hp.e(cmpwi(11,0)); hp.br(beq,'o')
hp.e(addi(3,12,L16(HPS)))
hp.L('o'); hp.e(lwz(0,0x14,1)); hp.e(mtlr(0)); hp.e(addi(1,1,0x10)); hp.e(blr())
put(HP,hp.done()); assert hp.pc<=HP+0x40
assert struct.unpack('>I',data[fo(0x80141268):fo(0x80141268)+4])[0]==0x4bf2a819
put(0x80141268,[b(0x80141268,HP,1)])
print('hero prompt hook',hex(hp.pc))
