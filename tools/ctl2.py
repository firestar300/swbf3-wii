import sys, time, os, struct, socket
sys.path.insert(0, r'D:/Dolphin-x64/debug_tools'); from gdb import Gdb; from dol import Dol; from ppcasm import *
N=Dol(sys.argv[1]); O=Dol(r'D:/Dolphin-x64/BF3/DATA/sys/main.orig.dol')
D=r'D:/Dolphin-x64/debug_tools/snaps'; os.makedirs(D,exist_ok=True)
out=open(os.path.join(D,'ctl2.log'),'w',buffering=1)
def log(*a): print(time.strftime('%H:%M:%S'),*a,file=out)
g=Gdb(); log('stop',g.cmd('?'))
def W(a,b): return g.cmd(f'M{a:x},{len(b):x}:'+bytes(b).hex())
runs=[]
for va,fo,sz,t in N.secs:
    for i in range(0,sz,4):
        a=va+i; nw=N.d[fo+i:fo+i+4]; ow=O.read(a,4)
        if nw!=ow:
            if runs and runs[-1][0]+len(runs[-1][1])==a: runs[-1][1]+=nw
            else: runs.append([a,bytearray(nw)])
for a,bts in runs:
    for k in range(0,len(bts),0x200): W(a+k,bts[k:k+0x200])
# force-input stub
F=0x80005c00; a=Asm(F)
a.e(stwx(3,18,16)); a.e(cmpwi(20,0)); a.br(bne,'back'); a.e(cmpwi(3,0)); a.br(ble,'back')
a.e(lis(12,0x8000)); a.e(lwz(11,0x5d20,12)); a.e(cmpwi(11,0)); a.br(beq,'prev')
a.e(lwz(10,0,21)); a.e(or_(10,10,11)); a.e(stw(10,0,21))
a.e(lwz(9,0x5d24,12)); a.e((31<<26)|(11<<21)|(8<<16)|(9<<11)|(60<<1))  # andc r8,r11,r9
a.e(lwz(10,4,21)); a.e(or_(10,10,8)); a.e(stw(10,4,21))
a.L('prev'); a.e(stw(11,0x5d24,12))
a.e(lwz(11,0x5d18,12)); a.e(cmpwi(11,0)); a.br(beq,'back')
a.e(lwz(10,0x5d10,12)); a.e(stw(10,0x20,21)); a.e(lwz(10,0x5d14,12)); a.e(stw(10,0x24,21)); a.e(li(10,2)); a.e(stb(10,0x5e,21))
a.L('back'); a.br(b,'ret')
a.labels['ret']=0x8000586c
code=a.done(); assert a.pc<=0x80005d10
W(F,b''.join(struct.pack('>I',w) for w in code)); W(0x80005d10,bytes(0x18))
W(0x80005868,struct.pack('>I',b(0x80005868,F)))
log('injected', len(runs), 'force stub', hex(F), hex(a.pc))
LO,HI=0x8073ed40,0x80ab7000
def drain():
    while True:
        try: r=g.recv(timeout=0.7)
        except Exception: return
        log('drained',repr(r))
def stop():
    g.s.sendall(bytes([3]))
    try:
        r=g.recv(timeout=3)
    except Exception as e:
        r='timeout'
    log('break reply',repr(r))
    if r[:1] in ('T','S'):
        drain(); return r
    for i in range(20):
        time.sleep(0.2)
        q=g.cmd('?')
        log('? ->',repr(q))
        if q[:1] in ('T','S'):
            drain(); return q
    raise RuntimeError('could not stop')
import traceback
g.send('c')
try:
 while True:
     time.sleep(0.2)
     for f in sorted(os.listdir(D)):
         p=f.split('_')
         if p[0] not in ('press','aim','snap','hold'): continue
         os.remove(os.path.join(D,f))
         r=stop()
         if p[0]=='press':   # press_MASK_SECONDS
             W(0x80005d20,struct.pack('>I',int(p[1],16))); g.send('c'); time.sleep(float(p[2])); stop(); W(0x80005d20,bytes(4))
         elif p[0]=='aim':
             if p[1]=='off': W(0x80005d18,bytes(4))
             else: W(0x80005d10,struct.pack('>ffI',float(p[1]),float(p[2]),1))
         elif p[0]=='snap':
             t0=time.time(); open(os.path.join(D,p[1]+'.bin'),'wb').write(g.mem(LO,HI-LO)); log('snap',p[1],'%.0fs'%(time.time()-t0))
         log('done',f,r)
         g.send('c')

except Exception:
    log(traceback.format_exc())
