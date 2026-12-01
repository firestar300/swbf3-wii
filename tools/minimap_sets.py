# Minimap pictures: every level's setup has a "minimapsets" list (one string per map layer:
#   "misctex/hud/tat_minimap;hmin,hmax;x0,z0,x1,z1,x2,z2,x3,z3;u0,v0,u1,v1,u2,v2,u3,v3")
# and the prototype reads it (0x802BAC88: getter for "minimapsets" into [r1+0xC]) but never uses it,
# so the minimap object (r24) keeps 0 layers and the minimap has no picture. As the PC port's
# "level setup", parse the list and fill the minimap object:
#   +0xF8+4L texture handle, +0x108+8L height min/max, +0x128+32L corners (8 floats),
#   +0x1A8+32L picture coordinates (8 floats), byte +0x228 layer count (4 layers at most).
# The code goes into two unreferenced code runs of text1 (no branch, pointer word or lis/addi pair in
# the whole DOL points into them): A = 0x80416914..0x80416A3F, B = 0x80416CA4..0x80416D9F,
# C = 0x8053280C..0x80532897.
def _xx(rs,ra,rb,xo): return (31<<26)|(rs<<21)|(ra<<16)|(rb<<11)|(xo<<1)
def lwzx_(rt,ra,rb): return _xx(rt,ra,rb,23)
def stfsx_(fs,ra,rb): return _xx(fs,ra,rb,663)
def frsp_(ft,fb): return (63<<26)|(ft<<21)|(fb<<11)|(12<<1)
def cmpw_(ra,rb): return (31<<26)|(ra<<16)|(rb<<11)
def stmw_(rs,off,ra): return (47<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def lmw_(rt,off,ra): return (46<<26)|(rt<<21)|(ra<<16)|(off&0xffff)
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def slwi_(ra,rs,n): return rlwinm_(ra,rs,n,0,31-n)
BCTRL=0x4e800421
MSA=0x80416914; MSA_END=0x80416A40; MSB=0x80416CA4; MSB_END=0x80416DA0; MSC=0x8053280C; MSC_END=0x80532898; HOOK=0x802BAC8C
assert struct.unpack('>I',data[fo(MSC):fo(MSC)+4])[0]==0x9421fff0
assert struct.unpack('>I',data[fo(MSA):fo(MSA)+4])[0]==0x9421fff0 and struct.unpack('>I',data[fo(MSB):fo(MSB)+4])[0]==0x9421fff0
assert struct.unpack('>I',data[fo(HOOK):fo(HOOK)+4])[0]==0x39610130   # addi r11,r1,0x130
F=0x80                     # our frame; caller's r1 = r1+F
def build(ext):
    ms=Asm(MSA); ms.labels.update(ext)
    ms.e(stwu_(1,-F,1)); ms.e(mflr(0)); ms.e(stw(0,F+4,1)); ms.e(stmw_(25,0x64,1))
    ms.e(mr(31,24)); ms.e(cmpwi(31,0)); ms.br(beq,'out')
    ms.e(lbz(0,0x228,31)); ms.e(cmpwi(0,0)); ms.br(bne,'out')          # already has layers
    ms.e(lwz(30,F+0xc,1)); ms.e(cmpwi(30,0)); ms.br(beq,'out')         # the "minimapsets" list
    ms.e(lwz(12,0,30)); ms.e(lwz(12,0x28,12)); ms.e(mtctr(12)); ms.e(mr(3,30)); ms.e(BCTRL)  # count
    ms.e(mr(29,3)); ms.e(cmpwi(29,0)); ms.br(ble,'out')
    ms.e(li(28,0)); ms.e(li(27,0))
    ms.L('loop'); ms.e(cmpw_(28,29)); ms.br(bge,'done'); ms.e(cmpwi(27,4)); ms.br(bge,'done')
    ms.e(li(0,0)); ms.e(stw(0,8,1))
    ms.e(lwz(12,0,30)); ms.e(lwz(12,0x40,12)); ms.e(mtctr(12))
    ms.e(mr(3,30)); ms.e(mr(4,28)); ms.e(addi(5,1,8)); ms.e(li(6,0)); ms.e(li(7,0)); ms.e(BCTRL)  # entry string -> [r1+8]
    ms.e(lwz(26,8,1)); ms.e(cmpwi(26,0)); ms.br(beq,'next')
    ms.e(addi(4,1,0x10)); ms.e(li(5,0x4f))                             # texture name: up to ';'
    ms.L('cp'); ms.e(lbz(0,0,26)); ms.e(cmpwi(0,0x3b)); ms.br(beq,'cpend'); ms.e(cmpwi(0,0)); ms.br(beq,'next')
    ms.e(stb(0,0,4)); ms.e(addi(4,4,1)); ms.e(addi(26,26,1)); ms.e(addi(5,5,-1)); ms.e(cmpwi(5,0)); ms.br(bne,'cp'); ms.br(b,'next')
    ms.L('cpend'); ms.e(mr(25,4)); ms.e(addi(26,26,1)); ms.br(b,'tex')
    # C: load "<name>_wii" (a smaller loose copy, see make_minimap_wit.py) if there is one, else <name>
    mc=Asm(MSC); mc.labels.update(ext); mc.labels['texload']=0x80392cc0
    mc.L('tex'); mc.e(lis(0,0x5f77)); mc.e(ori(0,0,0x6969)); mc.e(stw(0,0,25)); mc.e(li(0,0)); mc.e(stb(0,4,25))
    mc.e(addi(3,1,0x10)); mc.e(lis(4,1)); mc.e(ori(4,4,0x6000)); mc.e(li(5,0)); mc.e(li(6,0)); mc.br(b,'texload',1)
    mc.e(cmplwi(3,0x600)); mc.br(blt,'texok')
    mc.e(li(0,0)); mc.e(stb(0,0,25))
    mc.e(addi(3,1,0x10)); mc.e(li(4,0x6000)); mc.e(li(5,0)); mc.e(li(6,0)); mc.br(b,'texload',1)
    mc.e(cmplwi(3,0x600)); mc.br(blt,'texok'); mc.br(b,'next')   # (bc cannot reach 'next')
    mc.L('texok'); mc.e(slwi_(4,27,2)); mc.e(add(4,4,31)); mc.e(stw(3,0xf8,4))
    mc.e(li(25,0)); mc.br(b,'num')
    mb=Asm(MSB); mb.labels.update(ext); mb.labels.update({k:v for k,v in ms.labels.items() if k in ('loop',)})
    # 18 numbers, separated by ',' or ';'
    mb.L('num'); mb.e(mr(3,26)); mb.labels['atof']=0x80478de8; mb.br(b,'atof',1)
    mb.e(frsp_(1,1)); mb.e(slwi_(0,25,2)); mb.e(addi(4,1,0x10)); mb.e(stfsx_(1,4,0))
    mb.L('adv'); mb.e(lbz(0,0,26)); mb.e(cmpwi(0,0)); mb.br(beq,'nn'); mb.e(addi(26,26,1))
    mb.e(cmpwi(0,0x2c)); mb.br(beq,'nn'); mb.e(cmpwi(0,0x3b)); mb.br(bne,'adv')
    mb.L('nn'); mb.e(addi(25,25,1)); mb.e(cmpwi(25,18)); mb.br(blt,'num')
    mb.e(slwi_(4,27,3)); mb.e(add(4,4,31)); mb.e(lwz(0,0x10,1)); mb.e(stw(0,0x108,4)); mb.e(lwz(0,0x14,1)); mb.e(stw(0,0x10c,4))
    mb.e(slwi_(4,27,5)); mb.e(add(4,4,31)); mb.e(li(5,0))
    mb.L('cl'); mb.e(addi(6,1,0x18)); mb.e(lwzx_(0,6,5)); mb.e(addi(6,4,0x128)); mb.e(stwx(0,6,5))
    mb.e(addi(6,1,0x38)); mb.e(lwzx_(0,6,5)); mb.e(addi(6,4,0x1a8)); mb.e(stwx(0,6,5))
    mb.e(addi(5,5,4)); mb.e(cmpwi(5,32)); mb.br(blt,'cl')
    mb.e(addi(27,27,1))
    mb.L('next'); mb.e(addi(28,28,1)); mb.br(b,'loop')
    mb.L('done'); mb.e(stb(27,0x228,31))
    mb.L('out'); mb.e(lmw_(25,0x64,1)); mb.e(lwz(0,F+4,1)); mb.e(mtlr(0)); mb.e(addi(1,1,F))
    mb.e(addi(11,1,0x130)); mb.e(blr())                                  # original instruction
    return ms,mb,mc
ms,mb,mc=build({'num':MSB,'next':MSB,'done':MSB,'out':MSB,'loop':MSA,'tex':MSC})
ext={k:mb.labels[k] for k in ('num','next','done','out')}; ext['loop']=ms.labels['loop']; ext['tex']=mc.labels['tex']
ms,mb,mc=build(ext)
put(MSA,ms.done()); assert ms.pc<=MSA_END, hex(ms.pc)
put(MSB,mb.done()); assert mb.pc<=MSB_END, hex(mb.pc)
put(MSC,mc.done()); assert mc.pc<=MSC_END, hex(mc.pc)
put(HOOK,[b(HOOK,MSA,1)])
print('minimapsets parser',hex(MSA),'..',hex(ms.pc),'+',hex(MSB),'..',hex(mb.pc),'+',hex(MSC),'..',hex(mc.pc))
