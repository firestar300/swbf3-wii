# Round corner minimap (as the PC port): the corner map draws each map layer as one quad (triangle strip,
# 0x800FFE98..0x800FFF2C) clipped by the square corner viewport. In the corner view (map object r25,
# byte +0x42 == 0) draw it instead as a disc (triangle fan, 32 segments) centred on the map camera
# ([r25+0xAC], [r25+0xB0]) with the camera's half extent [r25+0xA0] as radius; each vertex's picture
# coordinates come from the layer's quad (corners [r18], coordinates [r19]) by the affine map.
# Icons outside the disc: the icon loop computes each icon's position in the corner view at [r1+0x10] (0x80100140);
# ICHK (0x80539C24, called from 0x80100144) moves the ones outside the disc far away, out of the corner
# viewport (the quad count is fixed by GXBegin, so they cannot just be skipped).
# The code is spread over unreferenced code runs of 0x80532000..0x80539E08 (all within +-32 KB so the
# conditional branches reach), chained with b.
import math
def fdivs_(ft,fa,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(18<<1)
def fmsubs_(ft,fa,fc,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(fc<<6)|(28<<1)
def fnmsubs_(ft,fa,fc,fb): return (59<<26)|(ft<<21)|(fa<<16)|(fb<<11)|(fc<<6)|(30<<1)
def stwu_(rs,off,ra): return (37<<26)|(rs<<21)|(ra<<16)|(off&0xffff)
def fbits(x): return struct.unpack('>I',struct.pack('>f',x))[0]

class Multi:
    """Assemble a list of ops over several caves, chaining them with b."""
    def __init__(s,caves): s.caves=caves; s.ops=[]
    def e(s,w): s.ops.append(('i',w))
    def br(s,fn,lab,*a): s.ops.append(('b',fn,lab,a))
    def L(s,name): s.ops.append(('L',name))
    def place(s,ext):
        labels=dict(ext); out=[]; ci=0; pc,end=s.caves[0]
        for op in s.ops:
            if op[0]=='L': labels[op[1]]=pc; continue
            if pc+4>=end:                                   # keep one slot for the chain jump
                ci+=1; nxt=s.caves[ci][0]; out.append((pc,('j',nxt))); pc,end=s.caves[ci]
            out.append((pc,op)); pc+=4
        words=[]
        for a,op in out:
            if op[0]=='i': w=op[1]
            elif op[0]=='j': w=b(a,op[1])
            else:
                w=op[1](a,labels[op[2]],*op[3])
                if op[1] is not b: assert abs(labels[op[2]]-a)<0x8000, (hex(a),op[2])
            words.append((a,w))
        return words,labels

N=32
DCAVES=[(0x8053220c,0x8053226c),(0x80532f74,0x80532fcc),(0x80533058,0x805330c0),(0x80533368,0x805333b4),
        (0x80539404,0x8053947c)]
for a_,e_ in DCAVES[:-1]: assert struct.unpack('>I',data[fo(a_):fo(a_)+4])[0]>>16==0x9421, hex(a_)
m=Multi(DCAVES)
m.e(lbz(0,0x42,25)); m.e(cmpwi(0,0)); m.br(bne,'orig')                       # big map: the original quad
m.e(stwu_(1,-0x40,1)); m.e(mflr(0)); m.e(stw(0,0x44,1))
for off,val in ((8,math.cos(2*math.pi/N)),(0xc,math.sin(2*math.pi/N)),(0x10,1.0)):
    v=fbits(val); m.e(lis(0,v>>16)); m.e(ori(0,0,v&0xffff)); m.e(stw(0,off,1))
m.e(li(3,0)); m.e(li(4,5)); m.e(li(5,N+2)); m.e(li(6,0x13)); m.br(b,'begin',1)  # triangle fan, N+2 vertices
m.e(cmpwi(3,0)); m.br(beq,'out')
m.e(lfs(1,0,18)); m.e(lfs(2,4,18))                                             # A
m.e(lfs(3,0x18,18)); m.e(fsubs(3,3,1)); m.e(lfs(4,0x1c,18)); m.e(fsubs(4,4,2))  # e1 = B - A
m.e(lfs(5,8,18)); m.e(fsubs(5,5,1)); m.e(lfs(6,0xc,18)); m.e(fsubs(6,6,2))      # e2 = C - A
m.e(fmuls(7,3,6)); m.e(fmuls(0,4,5)); m.e(fsubs(7,7,0)); m.e(lfs(0,0x10,1)); m.e(fdivs_(7,0,7))  # 1/det
m.e(lfs(8,0,19)); m.e(lfs(9,4,19))                                             # uv(A)
m.e(lfs(10,0x18,19)); m.e(fsubs(10,10,8)); m.e(lfs(11,0x1c,19)); m.e(fsubs(11,11,9))
m.e(lfs(12,8,19)); m.e(fsubs(12,12,8)); m.e(lfs(13,0xc,19)); m.e(fsubs(13,13,9))
for slot,(d1,d2,ea,eb) in ((0x14,(10,12,6,4)),(0x18,(11,13,6,4)),(0x1c,(12,10,3,5)),(0x20,(13,11,3,5))):
    # du/dx=(du1*e2z-du2*e1z)/det, dv/dx, du/dz=(du2*e1x-du1*e2x)/det, dv/dz
    m.e(fmuls(0,d1,ea)); m.e(fnmsubs_(0,d2,eb,0)); m.e(fmuls(0,0,7)); m.e(stfs(0,slot,1))
m.e(fmr(6,8)); m.e(fmr(7,9))
m.e(lfs(4,0xac,25)); m.e(lfs(5,0xb0,25)); m.e(fsubs(1,4,1)); m.e(fsubs(2,5,2))  # centre, d = centre - A
m.e(lfs(8,0x14,1)); m.e(lfs(9,0x1c,1)); m.e(lfs(10,0x18,1)); m.e(lfs(11,0x20,1))  # dudx dudz dvdx dvdz
m.e(fmadds(6,8,1,6)); m.e(fmadds(6,9,2,6)); m.e(fmadds(7,10,1,7)); m.e(fmadds(7,11,2,7))  # uv(centre)
m.e(lfs(12,0xa0,25)); m.e(fsubs(13,12,12))                                     # (c, s) = (R, 0)
m.e(fmr(1,6)); m.e(fmr(2,7)); m.br(b,'tex',1)
m.e(fmr(1,4)); m.e(fsubs(2,4,4)); m.e(fmr(3,5)); m.br(b,'pos',1)
m.e(li(0,N+1)); m.e(mtctr(0))
m.L('loop')
m.e(fmadds(1,8,12,6)); m.e(fmadds(1,9,13,1)); m.e(fmadds(2,10,12,7)); m.e(fmadds(2,11,13,2)); m.br(b,'tex',1)
m.e(fadds(1,4,12)); m.e(fsubs(2,4,4)); m.e(fadds(3,5,13)); m.br(b,'pos',1)
m.e(lfs(0,8,1)); m.e(lfs(1,0xc,1)); m.e(fmuls(2,12,1)); m.e(fmuls(3,13,1))
m.e(fmsubs_(12,12,0,3)); m.e(fmadds(13,13,0,2))                                # rotate (c, s)
m.br(bdnz,'loop')
m.e(li(3,0)); m.e(li(4,0)); m.br(b,'end',1)
m.L('out'); m.e(lwz(0,0x44,1)); m.e(mtlr(0)); m.e(addi(1,1,0x40)); m.br(b,'next')
m.L('orig'); m.e(li(3,0)); m.br(b,'quad')
words,dl=m.place({'begin':0x803daf10,'tex':0x803dc780,'pos':0x803dc718,'end':0x803dafb4,'next':0x800fff30,'quad':0x800ffe9c})
for a_,w_ in words: put(a_,[w_])
DISC=DCAVES[0][0]
assert struct.unpack('>I',data[fo(0x800ffe98):fo(0x800ffe98)+4])[0]==0x38600000
put(0x800ffe98,[b(0x800ffe98,DISC)])
print('minimap disc',hex(DISC),'last word',hex(words[-1][0]),len(words),'words')

ICHK=0x80539c24; ic=Asm(ICHK)
assert struct.unpack('>I',data[fo(ICHK):fo(ICHK)+4])[0]>>16==0x9421
# [r1+0x10] is the icon's position projected by the map camera (0x80079A38): 0..1 across the corner
# view, centre (0.5, 0.5); the disc is the circle of radius 0.5 around it.
ic.e(lbz(0,0x42,25)); ic.e(cmpwi(0,0)); ic.br(bne,'ret')
ic.e(lis(12,0x8062)); ic.e(lfs(1,-0x5b40,12))                               # 0.5
ic.e(lfs(0,0x10,1)); ic.e(fsubs(0,0,1)); ic.e(lfs(2,0x14,1)); ic.e(fsubs(2,2,1))
ic.e(fmuls(0,0,0)); ic.e(fmadds(0,2,2,0)); ic.e(fmuls(1,1,1))
ic.e(fcmpu(0,0,1)); ic.br(ble,'ret')
ic.e(lis(0,0x47c3)); ic.e(stw(0,0x10,1))                                   # x = 99840.0
ic.L('ret'); ic.e(addi(15,1,0xf8)); ic.e(blr())
put(ICHK,ic.done()); assert ic.pc<=0x80539c70, hex(ic.pc)
assert struct.unpack('>I',data[fo(0x80100144):fo(0x80100144)+4])[0]==0x39e100f8
put(0x80100144,[b(0x80100144,ICHK,1)])
print('minimap icon clip',hex(ICHK),'..',hex(ic.pc))
