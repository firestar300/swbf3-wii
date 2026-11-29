import sys, time, struct
sys.path.insert(0, r'D:/Dolphin-x64/debug_tools'); from gdb import Gdb; from dol import Dol
N=Dol(sys.argv[1]); O=Dol(r'D:/Dolphin-x64/BF3/DATA/sys/main.orig.dol')
out=open(r'D:/Dolphin-x64/debug_tools/inject_full.log','w',buffering=1)
g=Gdb(); print('stop',g.cmd('?'),file=out)
runs=[]
for va,fo,sz,t in N.secs:
    for i in range(0,sz,4):
        a=va+i; nw=N.d[fo+i:fo+i+4]; ow=O.read(a,4)
        if nw!=ow:
            if runs and runs[-1][0]+len(runs[-1][1])==a: runs[-1][1]+=nw
            else: runs.append([a,bytearray(nw)])
for a,bts in runs:
    for k in range(0,len(bts),0x200):
        ch=bts[k:k+0x200]; r=g.cmd(f'M{a+k:x},{len(ch):x}:'+bytes(ch).hex())
print('runs',len(runs),[(hex(a),len(b)) for a,b in runs],file=out)
print(g.cmd('Z0,80006014,4'),g.cmd('Z0,80000300,4'),file=out)
g.send('c'); print('hit',g.recv(),file=out)
while True: time.sleep(3600)
