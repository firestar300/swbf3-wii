import struct, sys
from capstone import *
class Dol:
    def __init__(s, path):
        d=open(path,'rb').read(); s.d=d
        off=struct.unpack('>18I',d[0:72]); addr=struct.unpack('>18I',d[72:144]); sz=struct.unpack('>18I',d[144:216])
        s.secs=[(addr[i],off[i],sz[i],i<7) for i in range(18) if sz[i]]
        s.bss=struct.unpack('>3I',d[216:228])
    def read(s,a,n):
        for va,fo,sz,t in s.secs:
            if va<=a<va+sz: return s.d[fo+a-va:fo+a-va+n]
        return None
    def u32(s,a): return struct.unpack('>I',s.read(a,4))[0]
md=Cs(CS_ARCH_PPC,CS_MODE_32|CS_MODE_BIG_ENDIAN)
def dis(dol,a,n):
    b=dol.read(a,n*4)
    for i in range(n):
        w=b[i*4:i*4+4]; ins=list(md.disasm(w,a+i*4))
        print(f"{a+i*4:08x}: {w.hex()}  "+(f"{ins[0].mnemonic} {ins[0].op_str}" if ins else "???"))
if __name__=='__main__':
    dol=Dol(sys.argv[1])
    if len(sys.argv)<3:
        for x in dol.secs: print([hex(v) if isinstance(v,int) else v for v in x])
        print([hex(x) for x in dol.bss])
    else: dis(dol,int(sys.argv[2],16),int(sys.argv[3]))
