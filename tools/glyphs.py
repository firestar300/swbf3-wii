# Button icons ("glyphs") with a Classic Controller.
# Executed from build_ui.py after console_ctl.py (needs data/fo/put/L16/CLASSIC, ppcasm).
# The glyph draw code (0x80344A14) binds the texture misctex/buttons/padbuttons (handle at 0x806E2D24) and looks up
# each glyph char in a 28-entry table at 0x806FB330 (char, cell x, cell y; cells are 64x60 in a 384x240 sheet).
# With a Classic Controller we bind padbuttons_classic.wit instead (a loose file on the disc, loaded once with the
# loose-file flag 0x10000) and rewrite the cell table for the current context (infantry / hero / vehicle), so each
# Wii button icon shows the Classic button that now drives it.
def sth_(rs,off,ra): return (44<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def mulli_(rt,ra,imm): return (7<<26)|(rt<<21)|(ra<<16)|(imm&0xffff)
def addr_(rt,ra,rb): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(266<<1)
TAB=0x806fb330
ORIG=[(0,2),(1,2),(2,2),(3,2),(0,0),(1,0),(4,2),(5,2),(2,0),(2,0),(3,0),(3,0),(3,1),(3,1),(0,1),(0,1),(4,3),(1,1),(2,1),(4,0),(5,0),(4,1),(5,1),(0,3),(1,3),(2,3),(3,3),(5,3)]
import struct as _st
for i,(x,y) in enumerate(ORIG):
    assert _st.unpack('>hh',data[fo(TAB+6*i+2):fo(TAB+6*i+6)])==(x,y), i
# glyph index in the table -> Wii button: 0 A, 1 C, 2 B, 3 Z, 6/7 motion, 16 HOME, 17 minus, 18 plus, 21 one, 22 two, 23-26 D-pad L R U D
a_,b_,x_,y_,L_,R_,ZL_,ZR_,HOME_,MINUS_,NONE_=(0,2),(1,2),(2,2),(3,2),(4,1),(5,1),(4,2),(5,2),(4,3),(1,1),(5,3)
def ctx(A,C,minus,dU):
    t=list(ORIG); t[0]=A; t[1]=C; t[2]=ZR_; t[3]=ZL_; t[6]=NONE_; t[7]=NONE_; t[21]=HOME_; t[22]=MINUS_; t[17]=minus; t[25]=dU; t[26]=x_
    return t
TABLES=[ORIG, ctx(b_,R_,a_,L_), ctx(b_,R_,NONE_,y_), ctx(R_,L_,NONE_,y_)]   # Wii, infantry, hero, vehicle
TABLES[3][22]=b_   # vehicle: Wii 'two' (switch seats / pilot and bomber view) now comes from b only
TABLES[3][17]=b_   # vehicle: the switch seats prompts use the tag [minus] (tools/switch_seats_prompt.py); '-' shows the scores there
# menus and pause use the by-name translation of the KPAD hook: a->A, b->B, L->C, ZL->Z, x->1, y->2
MENU=list(ORIG); MENU[0]=a_; MENU[1]=L_; MENU[2]=b_; MENU[3]=ZL_; MENU[6]=NONE_; MENU[7]=NONE_; MENU[21]=x_; MENU[22]=y_
TABLES.append(MENU)
GTAB=0x800051a4; GNAME=0x800050bc; GCODE=0x80005468; CTXV=0x800057e0; CLSH=0x800057e4
blob=bytes(x|(y<<4) for t in TABLES for (x,y) in t); assert len(blob)<=0x90
for a__,n__ in ((GTAB,0x90),(GNAME,0x78),(GCODE,0xcc)): assert all(v==0 for v in data[fo(a__):fo(a__)+n__]), hex(a__)
assert all(v==0 for v in data[fo(CTXV):fo(CTXV)+8])
data[fo(GTAB):fo(GTAB)+len(blob)]=blob
nm=b'misctex/buttons/padbuttons_classic\0'; data[fo(GNAME):fo(GNAME)+len(nm)]=nm
g=Asm(GCODE)
g.e(mflr(0)); g.e(stwu_(1,-0x20,1)); g.e(stw(0,0x24,1))
# leaf: rewrite the glyph cell table for the current controller / context; returns r11 = Classic flag, r12 = 0x80000000
TSUB=0x800043b0; t=Asm(TSUB)
assert all(v==0 for v in data[fo(TSUB):fo(TSUB)+0x84])
t.e(lis(12,0x8000)); t.e(lbz(11,L16(CLASSIC),12)); t.e(li(10,0)); t.e(cmpwi(11,0)); t.br(beq,'tab')
t.e(lbz(10,L16(CTXV),12)); t.e(addi(10,10,1))
t.e(lis(9,hi(INGAME))); t.e(lbz(9,L16(INGAME),9)); t.e(cmpwi(9,0)); t.br(bne,'tab'); t.e(li(10,4))
t.L('tab'); t.e(mulli_(10,10,28)); t.e(addi(9,12,L16(GTAB))); t.e(addr_(9,9,10))
t.e(lis(8,hi(TAB))); t.e(addi(8,8,L16(TAB))); t.e(li(7,28)); t.e(mtctr(7))
t.L('lp'); t.e(lbz(6,0,9)); t.e(clrlwi(5,6,28)); t.e(sth_(5,2,8)); t.e(srwi(5,6,4)); t.e(sth_(5,4,8))
t.e(addi(9,9,1)); t.e(addi(8,8,6)); t.br(bdnz,'lp'); t.e(blr())
put(TSUB,t.done()); assert t.pc<=TSUB+0x84, hex(t.pc)
g.labels['tsub']=TSUB; g.br(b,'tsub',1)
g.e(lis(3,0x806e)); g.e(lwz(3,0x2d24,3))
g.e(cmpwi(11,0)); g.br(beq,'out')
g.e(lwz(4,L16(CLSH),12)); g.e(cmpwi(4,0)); g.br(bne,'have')
g.e(lis(3,0x8000)); g.e(addi(3,3,L16(GNAME))); g.e(lis(4,1)); g.e(ori(4,4,0x6000))
g.labels['texload']=0x80392cc0; g.br(b,'texload',1)
g.e(addi(4,3,2)); g.e(lis(12,0x8000)); g.e(stw(4,L16(CLSH),12))
g.L('have'); g.e(addi(3,4,-2)); g.e(cmpwi(3,-1)); g.br(bne,'out'); g.e(lis(3,0x806e)); g.e(lwz(3,0x2d24,3))
g.L('out'); g.e(lwz(0,0x24,1)); g.e(mtlr(0)); g.e(addi(1,1,0x20)); g.e(blr())
put(GCODE,g.done()); assert g.pc<=GCODE+0xcc, hex(g.pc)
assert _st.unpack('>I',data[fo(0x80344a4c):fo(0x80344a4c)+4])[0]==0x80632d24
put(0x80344a4c,[b(0x80344a4c,GCODE,1)])
print('glyphs code end',hex(g.pc))
