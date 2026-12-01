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
F=0x80004a68; a=Asm(F)
a.e(stwx(3,18,16)); a.e(cmpwi(20,0)); a.br(bne,'back'); a.e(cmpwi(3,0)); a.br(ble,'back')
a.e(lis(12,0x8000)); a.e(lwz(11,0x4c20,12)); a.e(cmpwi(11,0)); a.br(beq,'prev')
a.e(lwz(10,0,21)); a.e(or_(10,10,11)); a.e(stw(10,0,21))
a.e(lwz(9,0x4c24,12)); a.e((31<<26)|(11<<21)|(8<<16)|(9<<11)|(60<<1))  # andc r8,r11,r9
a.e(lwz(10,4,21)); a.e(or_(10,10,8)); a.e(stw(10,4,21))
a.L('prev'); a.e(stw(11,0x4c24,12))
a.e(lwz(11,0x4c30,12)); a.e(cmpwi(11,0)); a.br(beq,'noclassic')
a.e(lwz(9,0x4c48,12)); a.e(lwz(10,0x4c34,12)); a.e((31<<26)|(10<<21)|(8<<16)|(9<<11)|(60<<1))  # r8 = new presses
a.e(stw(10,0x4c48,12)); a.e(mtctr(3)); a.e(mr(7,21))
a.L('cl_loop')
a.e(li(9,2)); a.e(stb(9,0x5c,7)); a.e(stw(10,0x60,7)); a.e(stw(8,0x64,7)); a.e(li(8,0))
for o in (0x38,0x3c,0x40,0x44): a.e(lwz(9,0x4c00+o,12)); a.e(stw(9,0x6c+o-0x38,7))
a.e(addi(7,7,0x84)); a.br(bdnz,'cl_loop')
a.L('noclassic')
a.e(lwz(11,0x4c18,12)); a.e(cmpwi(11,0)); a.br(beq,'back')
a.e(lwz(10,0x4c10,12)); a.e(stw(10,0x20,21)); a.e(lwz(10,0x4c14,12)); a.e(stw(10,0x24,21)); a.e(li(10,2)); a.e(stb(10,0x5e,21))
a.L('back'); a.br(b,'ret')
a.labels['ret']=0x8000586c
code=a.done(); assert a.pc<=0x80004c00
W(F,b''.join(struct.pack('>I',w) for w in code)); W(0x80004c10,bytes(0x18))
W(0x80005868,struct.pack('>I',b(0x80005868,F)))
if len(sys.argv)>2 and sys.argv[2]=='pal60': W(0x800000cc,bytes([0,0,0,5])); log('tv mode 5')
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
         if p[0] not in ('press','aim','snap','hold','peek','poke','raw','cl','bpk','watch','bps','heap'): continue
         try: os.remove(os.path.join(D,f))
         except Exception:
             time.sleep(0.3); continue
         r=stop()
         if p[0]=='press':   # press_MASK_SECONDS
             W(0x80004c20,struct.pack('>I',int(p[1],16))); g.send('c'); time.sleep(float(p[2])); stop(); W(0x80004c20,bytes(4))
         elif p[0]=='aim':
             if p[1]=='off': W(0x80004c18,bytes(4))
             else: W(0x80004c10,struct.pack('>ffI',float(p[1]),float(p[2]),1))
         elif p[0]=='cl':   # cl_HOLDMASK_lx_ly_rx_ry  or cl_off
             if p[1]=='off': W(0x80004c30,bytes(4))
             else: W(0x80004c30,struct.pack('>IIffff',1,int(p[1],16),float(p[2]),float(p[3]),float(p[4]),float(p[5])))
         elif p[0]=='bpk':   # break at 0x80406704 for chan 0 and dump the sample the game will use
             reg=lambda n:int(g.cmd(f'p{n:x}'),16)
             g.cmd('Z0,80406704,4')
             for _ in range(8):
                 g.send('c'); g.recv()
                 if reg(3)==0: break
             log('bpk sample', g.mem(reg(6),0x84).hex()); g.cmd('z0,80406704,4')
         elif p[0]=='watch':   # watch_ADDR_LEN_N : read watchpoint, log N hits with backtrace
             reg=lambda n:int(g.cmd(f'p{n:x}'),16)
             rng=[(p[1],p[2])]+[(p[i],p[i+1]) for i in range(4,len(p)-1,2)]
             for a_,l_ in rng: log('Z3',a_,g.cmd(f'Z3,{a_},{l_}'))
             seen={}
             for _ in range(int(p[3])):
                 g.send('c'); r_=g.recv(); pc=reg(64)
                 r1=reg(1); fp=g.u32(r1); bt=[]
                 for _i in range(8):
                     if not (0x80000000<=fp<0x81800000): break
                     bt.append('%08x'%g.u32(fp+4)); fp=g.u32(fp)
                 k=(pc,tuple(bt[:3]))
                 if k not in seen: seen[k]=1; log('watch hit pc %08x lr %08x bt %s'%(pc,reg(67),' '.join(bt)))
             for a_,l_ in rng: log('z3',g.cmd(f'z3,{a_},{l_}'))
         elif p[0]=='raw':   # dump untouched KPAD samples of channel 0 (before any translation)
             reg=lambda n:int(g.cmd(f'p{n:x}'),16)
             g.cmd('Z0,80004a68,4')
             for _ in range(12):
                 g.send('c'); g.recv()
                 if reg(20)==0 and reg(3)>0:
                     n_=reg(3); log('raw n',n_,'s0',g.mem(reg(21),0x84).hex()); log('raw s1',g.mem(reg(21)+0x84,0x84).hex()); break
             g.cmd('z0,80004a68,4')
         elif p[0]=='bps':   # bps_N_addr1_addr2... : count breakpoint hits (pc, lr, r3..r6)
             reg=lambda n:int(g.cmd(f'p{n:x}'),16)
             for a_ in p[2:]: g.cmd(f'Z0,{a_},4')
             cnt={}
             for _ in range(int(p[1])):
                 g.send('c'); g.recv(); pc=reg(64); k=(pc,reg(67))
                 if k not in cnt: log('bp hit %08x lr %08x r3 %08x r4 %08x r5 %08x r6 %08x r28 %08x'%(pc,reg(67),reg(3),reg(4),reg(5),reg(6),reg(28)))
                 cnt[k]=cnt.get(k,0)+1
             for a_ in p[2:]: g.cmd(f'z0,{a_},4')
             log('bps counts',{('%08x'%a,'%08x'%b):c for (a,b),c in cnt.items()})
         elif p[0]=='heap':   # walk main heap block list, log free stats
             node=g.u32(0x8082ccd0); n=0; free=0; big=0; used=0; seen=set()
             while 0x90000000<=node<0x94000000 and node not in seen and n<200000:
                 seen.add(node); h=g.mem(node-8,0x10)
                 inuse=h[0]; sz=struct.unpack('>I',h[4:8])[0]; nxt=struct.unpack(">I",h[8:12])[0]
                 if inuse: used+=sz
                 else: free+=sz; big=max(big,sz)
                 n+=1; node=nxt
             log('heap blocks',n,'used %x free %x largest free %x'%(used,free,big),'stop at %08x'%node)
         elif p[0]=='poke':
             log('poke',p[1],p[2],W(int(p[1],16),bytes.fromhex(p[2])))
         elif p[0]=='peek':
             log('peek',p[1],g.mem(int(p[1],16),int(p[2],16)).hex())
         elif p[0]=='snap':
             t0=time.time(); open(os.path.join(D,p[1]+'.bin'),'wb').write(g.mem(LO,HI-LO)); log('snap',p[1],'%.0fs'%(time.time()-t0))
         log('done',f,r)
         g.send('c')

except Exception:
    log(traceback.format_exc())
