import sys,struct; sys.path.insert(0, r'D:/Dolphin-x64/debug_tools'); from dol import Dol
d=Dol('out/main_xfbfix2.dol')
targets={0x803a27fc:(3,6,5),0x803a2888:(3,7,6),0x803a1a64:(4,None,None),0x803a2900:(3,7,6)}
def sx(v): return v-0x10000 if v&0x8000 else v
def resolve(addr,reg):
    # backtrack linear instructions
    val={}
    seq=[]
    a=addr-4
    for i in range(40):
        seq.append(d.u32(a)); a-=4
    seq.reverse()
    regs={}
    for w in seq:
        op=w>>26; rd=(w>>21)&31; ra=(w>>16)&31; imm=w&0xffff
        if op==14: regs[rd]= (sx(imm) if ra==0 else (regs[ra]+sx(imm) if regs.get(ra) is not None else None))
        elif op==15: regs[rd]= ((imm<<16) if ra==0 else (regs[ra]+(imm<<16) if regs.get(ra) is not None else None))
        elif op==24: regs[ra]= (regs[rd]|imm) if rd in regs and regs[rd] is not None else None
        elif op==31 and ((w>>1)&0x3ff)==444 and rd==((w>>11)&31): regs[ra]=regs.get(rd)  # mr
        elif op in (32,34,40,42): regs[rd]=None
        elif op==18 and (w&1): regs={}
        else:
            if op==31: regs[(w>>21)&31 if ((w>>1)&0x3ff) not in (444,) else ra]=None
            elif op in (7,12,13,20,21,28,29,10,11): 
                if op in (20,21,28,29): regs[ra]=None
                else: regs[rd]=None
    return regs.get(reg) & 0xffffffff if regs.get(reg) is not None else None
def cstr(a):
    b=d.read(a,64) if a else None
    return b.split(b'\0')[0].decode('latin1') if b else '?'
rows=[]
for va,fo,sz,t in d.secs:
    if not t: continue
    for i in range(0,sz,4):
        w=struct.unpack('>I',d.d[fo+i:fo+i+4])[0]
        if (w>>26)==18 and (w&3)==1:
            off=w&0x3fffffc
            if off&0x2000000: off-=0x4000000
            dst=va+i+off
            if dst in targets:
                sr,lr_,fr=targets[dst]; site=va+i
                size=resolve(site,sr)
                if size and size>=0x40000:
                    line=resolve(site,lr_) if lr_ else None; f=resolve(site,fr) if fr else None
                    rows.append((size,site,dst,f,line))
rows.sort(reverse=True)
tot=0
for size,site,dst,f,line in rows:
    tot+=size
    print('%8x (%6.2f MB) site %08x alloc %08x file %s line %s'%(size,size/1048576,site,dst,cstr(f) if f and (0x80000000<=f<0x81800000) else hex(f) if f else '-', line))
print('total %.2f MB'%(tot/1048576))
