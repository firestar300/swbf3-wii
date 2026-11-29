import sys, time
sys.path.insert(0, r'D:/Dolphin-x64/debug_tools'); from gdb import Gdb; from dol import Dol
out=open(r'D:/Dolphin-x64/debug_tools/hunt17.log','w',buffering=1)
def log(*a): print(*a,file=out)
D=Dol(r'D:/Dolphin-x64/out/main_xfbfix2.dol')
g=Gdb(); log('stop',g.cmd('?'))
def reg(n): return int(g.cmd(f'p{n:x}'),16)
def W(a,data): g.cmd(f'M{a:x},{len(data):x}:'+data.hex())
log('lowmem before', g.mem(0x80003118,0x20).hex())
W(0x800000cc, bytes.fromhex('00000005'))
# make MEM2 look like a retail Wii: arena hi / IOS ranges
W(0x80003120, bytes.fromhex('93400000')); W(0x80003128, bytes.fromhex('933e0000')); W(0x80003130, bytes.fromhex('933e0000')); W(0x80003134, bytes.fromhex('93400000'))
log('lowmem after', g.mem(0x80003118,0x20).hex())
for a,n in ((0x80005fe0,0x40),(0x800060a4,4),(0x803a37e0,4),(0x803a38e8,4),(0x803e1464,4),(0x803eb208,4)): W(a, D.read(a,n))
log('Z3', g.cmd('Z3,93400000,c00000'))
log('Z0', g.cmd('Z0,80000300,4'), g.cmd('Z0,80006014,4'))
t0=time.time(); seen={}
for k in range(400):
    g.send('c'); r=g.recv(); pc=reg(64); lr=reg(67)
    key=pc
    seen[key]=seen.get(key,0)+1
    if seen[key]<=3: log('stop',r,'pc %08x lr %08x r3 %08x r4 %08x r5 %08x t=%.0f'%(pc,lr,reg(3),reg(4),reg(5),time.time()-t0))
    if pc in (0x80000300,0x80006014): break
log('done', seen)
