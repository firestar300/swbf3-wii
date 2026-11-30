# minimal PowerPC encoder for patch stubs
def _d(op,rt,ra,imm): return (op<<26)|(rt<<21)|(ra<<16)|(imm&0xffff)
def lwz(rt,off,ra): return _d(32,rt,ra,off)
def stw(rs,off,ra): return _d(36,rs,ra,off)
def lbz(rt,off,ra): return _d(34,rt,ra,off)
def stb(rs,off,ra): return _d(38,rs,ra,off)
def lhz(rt,off,ra): return _d(40,rt,ra,off)
def addi(rt,ra,imm): return _d(14,rt,ra,imm)
def li(rt,imm): return addi(rt,0,imm)
def addis(rt,ra,imm): return _d(15,rt,ra,imm)
def lis(rt,imm): return addis(rt,0,imm)
def ori(ra,rs,imm): return _d(24,rs,ra,imm)
def xori(ra,rs,imm): return _d(26,rs,ra,imm)
def xoris(ra,rs,imm): return _d(27,rs,ra,imm)
def andi_(ra,rs,imm): return _d(28,rs,ra,imm)
def cmpwi(ra,imm,cr=0): return (11<<26)|(cr<<23)|(ra<<16)|(imm&0xffff)
def cmplwi(ra,imm,cr=0): return (10<<26)|(cr<<23)|(ra<<16)|(imm&0xffff)
def _x(rs,ra,rb,xo,rc=0): return (31<<26)|(rs<<21)|(ra<<16)|(rb<<11)|(xo<<1)|rc
def or_(ra,rs,rb): return _x(rs,ra,rb,444)
def mr(ra,rs): return or_(ra,rs,rs)
def and_(ra,rs,rb): return _x(rs,ra,rb,28)
def and_dot(ra,rs,rb): return _x(rs,ra,rb,28,1)
def add(rt,ra,rb): return (31<<26)|(rt<<21)|(ra<<16)|(rb<<11)|(266<<1)
def stwx(rs,ra,rb): return _x(rs,ra,rb,151)
def mtctr(rs): return (31<<26)|(rs<<21)|(9<<16)|(467<<1)
def mflr(rt): return (31<<26)|(rt<<21)|(8<<16)|(339<<1)
def mtlr(rs): return (31<<26)|(rs<<21)|(8<<16)|(467<<1)
def blr(): return 0x4e800020
def b(frm,to,link=0): return 0x48000000|((to-frm)&0x3fffffc)|link
def bc(bo,bi,frm,to): return (16<<26)|(bo<<21)|(bi<<16)|((to-frm)&0xfffc)
def beq(frm,to,cr=0): return bc(12,cr*4+2,frm,to)
def bne(frm,to,cr=0): return bc(4,cr*4+2,frm,to)
def blt(frm,to,cr=0): return bc(12,cr*4+0,frm,to)
def bge(frm,to,cr=0): return bc(4,cr*4+0,frm,to)
def ble(frm,to,cr=0): return bc(4,cr*4+1,frm,to)
def bgt(frm,to,cr=0): return bc(12,cr*4+1,frm,to)
def bdnz(frm,to): return bc(16,0,frm,to)
def hi(x): return ((x>>16)+(1 if x&0x8000 else 0))&0xffff
def lo(x): return x&0xffff
class Asm:
    def __init__(s,base): s.base=base; s.code=[]; s.labels={}; s.fix=[]
    @property
    def pc(s): return s.base+4*len(s.code)
    def L(s,name): s.labels[name]=s.pc
    def e(s,w): s.code.append(w)
    def br(s,fn,name,*a): s.fix.append((len(s.code),fn,name,a)); s.code.append(0)
    def done(s):
        for i,fn,name,a in s.fix:
            s.code[i]=fn(s.base+4*i,s.labels[name],*a)
        return s.code
def lfs(ft,off,ra): return _d(48,ft,ra,off)
def stfs(fs,off,ra): return _d(52,fs,ra,off)
def fabs(ft,fb): return (63<<26)|(ft<<21)|(fb<<11)|(264<<1)
def fneg(ft,fb): return (63<<26)|(ft<<21)|(fb<<11)|(40<<1)
def fmuls(ft,fa,fc): return (59<<26)|(ft<<21)|(fa<<16)|(fc<<6)|(25<<1)
def fsubs(ft,fa,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(20<<1)
def fadds(ft,fa,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(21<<1)
def fmadds(ft,fa,fc,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(fc<<6)|(29<<1)
def cmplw(ra,rb,cr=0): return (31<<26)|(cr<<23)|(ra<<16)|(rb<<11)|(32<<1)
def clrlwi(ra,rs,n): return (21<<26)|(rs<<21)|(ra<<16)|(0<<11)|(n<<6)|(31<<1)
def srwi(ra,rs,n): return (21<<26)|(rs<<21)|(ra<<16)|((32-n)<<11)|(n<<6)|(31<<1)
def beqlr_(): return 0x4d820020
def rlwinm_(ra,rs,sh,mb,me): return (21<<26)|(rs<<21)|(ra<<16)|(sh<<11)|(mb<<6)|(me<<1)
def rlwimi_(ra,rs,sh,mb,me): return (20<<26)|(rs<<21)|(ra<<16)|(sh<<11)|(mb<<6)|(me<<1)
def lwzu_(rt,off,ra): return _d(33,rt,ra,off)
def stbu_(rs,off,ra): return _d(39,rs,ra,off)
def bnelr_(): return 0x4c820020
def fcmpu(crf,fa,fb): return (63<<26)|(crf<<23)|(fa<<16)|(fb<<11)
def fmr(ft,fb): return (63<<26)|(ft<<21)|(fb<<11)|(72<<1)
