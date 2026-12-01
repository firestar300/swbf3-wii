# ===== Console-style controls with a Classic Controller (layout of the PC port's PS3/360 scheme) =====
# Executed from build_ui.py (exec) with data/fo/put/L16/CLASSIC and ppcasm in scope.
# The game's input mapper (CPlayerInputMapper) reads raw Wii inputs into named entries (mapper+0x3C08, 0x38 bytes each,
# value at +0x30), then runs its rules (button -> action, per context). After the raw loop (0x8030923C) we rewrite the
# raw Wii inputs from the Classic Controller, per context (infantry / Jedi / vehicle); after the rules (0x80309544)
# a few actions that share one Wii input are clamped to their own Classic button.
def lwzx(rt,ra,rb): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(23<<1)
def oris(ra,rs,imm): return (25<<26)|(rs<<21)|(ra<<16)|(imm&0xffff)
def stwu(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def andd(ra,rs,rb): return (31<<26)|(rs<<21)|(ra<<16)|(rb<<11)|(28<<1)|1
def addr(rt,ra,rb): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(266<<1)
CB=dict(UP=0x0001,LEFT=0x0002,ZR=0x0004,X=0x0008,A=0x0010,Y=0x0020,B=0x0040,ZL=0x0080,R=0x0200,PLUS=0x0400,HOME=0x0800,MINUS=0x1000,L=0x2000,DOWN=0x4000,RIGHT=0x8000,
        ROLL_L=1<<16,ROLL_R=1<<17,ROLL_B=1<<18,ROLL_F=1<<19)
def M(*n): return sum(CB[x] for x in n)
#        raw Wii input   infantry                      Jedi / Sith                   vehicle / turret / passenger
RAWS=[('A',            M('B'),                       M('B'),                       M('R')),
      ('B',            M('ZR'),                      M('ZR'),                      M('ZR')),
      ('C',            M('R'),                       M('R'),                       M('L')),
      ('Z',            M('ZL'),                      M('ZL'),                      M('ZL')),
      ('one',          M('HOME'),                    M('HOME'),                    M('HOME')),
      ('two',          M('MINUS'),                   M('MINUS'),                   M('MINUS','B')),
      ('plus',         M('PLUS'),                    M('PLUS'),                    M('PLUS')),
      ('minus',        M('A'),                       0,                            0),
      ('digitalUp',    M('L'),                       M('Y'),                       M('Y')),
      ('digitalDown',  M('X','Y'),                   M('X','L'),                   M('X')),
      ('digitalLeft',  M('DOWN','LEFT'),             M('DOWN','LEFT'),             M('LEFT')),
      ('digitalRight', M('UP','RIGHT'),              M('UP','RIGHT'),              M('RIGHT')),
      ('lRoll',        0,                            M('ROLL_L'),                  M('ROLL_L')),
      ('rRoll',        0,                            M('ROLL_R'),                  M('ROLL_R')),
      ('uRoll',        0,                            M('ROLL_B'),                  M('ROLL_B')),
      ('dRoll',        0,                            M('ROLL_F'),                  M('ROLL_F'))]
FLAGS=['jedi','vehflying','hovering','inVehicle','passenger','onFixedGun']
CLAMPS=[('activate',M('X')),('weaponReload',M('Y')),('blockMeleeWeapon',M('L'))]
NAMES=[r[0] for r in RAWS]+FLAGS+[c[0] for c in CLAMPS]
NAMEBUF=0x80004768; PTRS=0x80005768; MCACHE=PTRS+4*len(NAMES); TABLE=0x80005d68
HOLD=0x800057d2; LSX=0x800057d4; LSY=0x800057d8
nb=b''.join(n.encode()+b'\0' for n in NAMES); assert len(nb)<=0xcc
for a_,n_ in ((NAMEBUF,0xcc),(PTRS,0xcc),(TABLE,0xcc)): assert all(x==0 for x in data[fo(a_):fo(a_)+n_]), hex(a_)
data[fo(NAMEBUF):fo(NAMEBUF)+len(nb)]=nb; assert MCACHE+4<=0x800057d0
tab=[r[1] for r in RAWS]+[r[2] for r in RAWS]+[r[3] for r in RAWS]; assert 4*len(tab)<=0xcc
put(TABLE,tab)
# hook 1: after the raw loop (replaces li r23,0)
H1=0x80004668; H1B=0x80005568; h=Asm(H1)
h.e(lis(12,0x8000)); h.e(lbz(0,L16(CLASSIC),12)); h.e(cmpwi(0,0)); h.br(beq,'out')
h.e(lwz(0,L16(MCACHE),12)); h.e(cmplw(0,28)); h.br(beq,'apply')
h.e(mflr(0)); h.e(stwu(1,-0x40,1)); h.e(stw(0,0x44,1)); h.e(stw(31,0x3c,1)); h.e(stw(30,0x38,1))
h.e(addi(30,12,L16(NAMEBUF))); h.e(li(31,0))
# keys are 32-byte zero-padded names (built by 0x800199B4, as the game's own lookups do)
h.L('rl'); h.e(addi(3,1,0x10)); h.e(mr(4,30)); h.labels['mkkey']=0x800199b4; h.br(b,'mkkey',1)
h.e(addi(3,28,0x3c08)); h.e(addi(4,1,0x10)); h.e(li(5,0)); h.labels['lookup']=0x80306534; h.br(b,'lookup',1)
h.e(lis(12,0x8000)); h.e(addi(11,12,L16(PTRS))); h.e(stwx(3,11,31))
h.L('sk'); h.e(lbz(0,0,30)); h.e(addi(30,30,1)); h.e(cmpwi(0,0)); h.br(bne,'sk')
h.e(addi(31,31,4)); h.e(cmpwi(31,4*len(NAMES))); h.br(blt,'rl')
h.e(stw(28,L16(MCACHE),12))
h.e(lwz(31,0x3c,1)); h.e(lwz(30,0x38,1)); h.e(lwz(0,0x44,1)); h.e(mtlr(0)); h.e(addi(1,1,0x40))
h.L('apply'); h.labels['apply2']=H1B; h.br(b,'apply2')
h.L('out'); h.e(li(23,0)); h.e(blr())
assert all(x==0 for x in data[fo(H1):fo(H1)+0xcc]); put(H1,h.done()); assert h.pc<=H1+0xcc, hex(h.pc)
g2=Asm(H1B)
g2.e(lis(12,0x8000)); g2.e(lhz(6,L16(HOLD),12))
# roll direction from the left stick while 'a' is held (Jedi / vehicles)
g2.e(andi_(0,6,CB['A'])); g2.br(beq,'noroll')
g2.e(lwz(7,L16(LSX),12)); g2.e(lwz(8,L16(LSY),12)); g2.e(lis(9,0x3ecd))
g2.e(clrlwi(10,7,1)); g2.e(cmplw(10,9)); g2.br(ble,'ny'); g2.e(srwi(10,7,31)); g2.e(cmpwi(10,0)); g2.br(beq,'rr')
g2.e(oris(6,6,1)); g2.br(b,'noroll')
g2.L('rr'); g2.e(oris(6,6,2)); g2.br(b,'noroll')
g2.L('ny'); g2.e(clrlwi(10,8,1)); g2.e(cmplw(10,9)); g2.br(ble,'fwd'); g2.e(srwi(10,8,31)); g2.e(cmpwi(10,0)); g2.br(beq,'fwd')
g2.e(oris(6,6,4)); g2.br(b,'noroll')
g2.L('fwd'); g2.e(oris(6,6,8))
g2.L('noroll'); g2.e(li(7,0))
for k,fl in enumerate(FLAGS):
    idx=NAMES.index(fl); val=64 if fl=='jedi' else 128
    g2.e(lwz(3,L16(PTRS+4*idx),12)); g2.e(cmpwi(3,0)); g2.br(beq,f'f{k}'); g2.e(lbz(0,0x30,3)); g2.e(cmpwi(0,0)); g2.br(beq,f'f{k}')
    g2.e(li(7,val)); g2.br(b,'cd'); g2.L(f'f{k}')
g2.L('cd'); g2.e(srwi(10,7,6)); g2.e(stb(10,L16(0x800057e0),12)); g2.e(addi(8,12,L16(TABLE))); g2.e(addr(8,8,7)); g2.e(addi(11,12,L16(PTRS))); g2.e(li(9,0))
g2.L('al'); g2.e(lwzx(3,11,9)); g2.e(cmpwi(3,0)); g2.br(beq,'an')
g2.e(lwzx(0,8,9)); g2.e(andd(0,0,6)); g2.e(li(0,0)); g2.br(beq,'st'); g2.e(li(0,1))
g2.L('st'); g2.e(stb(0,0x30,3))
g2.L('an'); g2.e(addi(9,9,4)); g2.e(cmpwi(9,4*len(RAWS))); g2.br(blt,'al')
g2.e(li(23,0)); g2.e(blr())
assert all(x==0 for x in data[fo(H1B):fo(H1B)+0x1cc]); put(H1B,g2.done()); assert g2.pc<=H1B+0x1cc, hex(g2.pc)
assert struct.unpack('>I',data[fo(0x8030923c):fo(0x8030923c)+4])[0]==0x3ae00000
put(0x8030923c,[b(0x8030923c,H1,1)])
# hook 2: after the rules (replaces lwz r15,-0x5F58(r26))
H2=0x80004868; c2=Asm(H2)
c2.e(lis(12,0x8000)); c2.e(lbz(0,L16(CLASSIC),12)); c2.e(cmpwi(0,0)); c2.br(beq,'o2')
c2.e(lwz(0,L16(MCACHE),12)); c2.e(cmplw(0,28)); c2.br(bne,'o2'); c2.e(lhz(6,L16(HOLD),12))
for k,(nm,mask) in enumerate(CLAMPS):
    idx=NAMES.index(nm)
    c2.e(lwz(3,L16(PTRS+4*idx),12)); c2.e(cmpwi(3,0)); c2.br(beq,f'c{k}'); c2.e(andi_(0,6,mask)); c2.br(bne,f'c{k}'); c2.e(li(0,0)); c2.e(stb(0,0x30,3)); c2.L(f'c{k}')
c2.L('o2'); c2.e(lwz(15,-0x5f58,26)); c2.e(blr())
assert all(x==0 for x in data[fo(H2):fo(H2)+0xcc]); put(H2,c2.done()); assert c2.pc<=H2+0xcc, hex(c2.pc)
assert struct.unpack('>I',data[fo(0x80309544):fo(0x80309544)+4])[0]==0x81faa0a8
put(0x80309544,[b(0x80309544,H2,1)])
print('console controls: names',len(NAMES),'hook1',hex(h.pc),hex(g2.pc),'hook2',hex(c2.pc))
